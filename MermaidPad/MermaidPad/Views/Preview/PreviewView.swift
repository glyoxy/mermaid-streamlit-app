// PreviewView.swift
// MermaidPad
//
// Slice 2: live SVG preview backed by WKWebView.
//
// Render lifecycle:
//   1. .onAppear  → scheduleRender() with a short leading delay
//   2. .onChange  → cancel previous Task, restart 400 ms debounce
//   3. Task body  → MainActor: capture source, set .rendering state
//                → await RenderService.shared.render(source:)   (actor hop)
//                → MainActor: update state to .success or .failure
//
// All state mutations happen on the MainActor.  RenderService serialises
// concurrent calls via actor isolation, so only one mmdc/npx process runs
// at a time.

import SwiftUI
import WebKit
import AppKit

// MARK: - WKWebView wrapper

/// NSViewRepresentable wrapper so WKWebView can be used in a SwiftUI hierarchy.
/// SVG content is delivered as a full HTML page via loadHTMLString().
private struct SVGWebView: NSViewRepresentable {

    let htmlContent: String

    func makeNSView(context: Context) -> WKWebView {
        let prefs = WKWebpagePreferences()
        prefs.allowsContentJavaScript = false  // no JS needed for static SVG

        let config = WKWebViewConfiguration()
        config.defaultWebpagePreferences = prefs

        let webView = WKWebView(frame: .zero, configuration: config)
        // Disable the native white background so our HTML controls the colour.
        webView.setValue(false, forKey: "drawsBackground")
        return webView
    }

    func updateNSView(_ webView: WKWebView, context: Context) {
        webView.loadHTMLString(htmlContent, baseURL: nil)
    }
}

// MARK: - Render state

private enum PreviewState {
    case idle
    case rendering
    case success(html: String, renderer: String, seconds: Double)
    case failure(message: String, lintIssues: [LintIssue])
}

private struct PreviewNotice: Identifiable {
    let id = UUID()
    let title: String
    let message: String
}

// MARK: - PreviewView

struct PreviewView: View {

    @Binding var document: MermaidDocument
    var renderRequestID: UUID? = nil

    @State private var state: PreviewState = .idle
    @State private var renderTask: Task<Void, Never>?
    @State private var exportTask: Task<Void, Never>?
    @State private var exportNotice: PreviewNotice?
    @State private var isExporting = false
    @State private var showingDiagnostics = false

    // 400 ms debounce — short enough to feel responsive, long enough to
    // avoid a subprocess per keystroke.
    private let debounce: UInt64 = 400_000_000

    // MARK: - Body

    var body: some View {
        VStack(spacing: 0) {
            toolbar
            Divider()
            contentPanel
        }
        .onChange(of: document.source) { _, _ in
            scheduleRender()
        }
        .onChange(of: renderRequestID) { _, _ in
            scheduleRender(immediate: true)
        }
        .onAppear {
            scheduleRender()
        }
        .onDisappear {
            renderTask?.cancel()
            exportTask?.cancel()
        }
        .sheet(isPresented: $showingDiagnostics) {
            RendererDiagnosticsView()
        }
        .alert(item: $exportNotice) { notice in
            Alert(
                title: Text(notice.title),
                message: Text(notice.message),
                dismissButton: .default(Text("OK"))
            )
        }
    }

    // MARK: - Toolbar

    @ViewBuilder
    private var toolbar: some View {
        HStack(spacing: 10) {
            Text("Preview")
                .font(.headline)
                .foregroundStyle(.primary)

            Spacer()

            // Renderer / timing badge shown when a result is available.
            if case .success(_, let renderer, let secs) = state {
                Text("\(renderer) · \(String(format: "%.1f", secs))s")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .transition(.opacity)
            }

            if case .rendering = state {
                ProgressView()
                    .scaleEffect(0.6)
                    .frame(width: 16, height: 16)
            }

            if isExporting {
                ProgressView()
                    .scaleEffect(0.6)
                    .frame(width: 16, height: 16)
            }

            Button {
                showingDiagnostics = true
            } label: {
                Image(systemName: "stethoscope")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.bordered)
            .help("Renderer diagnostics")

            Menu {
                ForEach(ExportFormat.allCases) { format in
                    Button("Export \(format.displayName)...") {
                        beginExport(format)
                    }
                }
            } label: {
                Label("Export", systemImage: "square.and.arrow.up")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.bordered)
            .disabled(isExporting || document.source.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)

            Button {
                scheduleRender(immediate: true)
            } label: {
                Label("Render", systemImage: "play.fill")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.borderedProminent)
            .disabled({ if case .rendering = state { return true }; return false }())
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(.bar)
        .animation(.default, value: rendererBadge)
    }

    // Stable value used to drive toolbar animation without making PreviewState Equatable.
    private var rendererBadge: String? {
        if case .success(_, let r, _) = state { return r }
        return nil
    }

    // MARK: - Content panel

    @ViewBuilder
    private var contentPanel: some View {
        switch state {

        case .idle:
            idlePlaceholder

        case .rendering:
            ZStack {
                Color(.textBackgroundColor)
                VStack(spacing: 14) {
                    ProgressView()
                        .scaleEffect(1.3)
                    Text("Rendering…")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }
            }

        case .success(let html, _, _):
            SVGWebView(htmlContent: html)
                .background(Color(.textBackgroundColor))

        case .failure(let message, let lintIssues):
            errorPanel(message: message, lintIssues: lintIssues)
        }
    }

    // MARK: - Idle placeholder

    private var idlePlaceholder: some View {
        ZStack {
            Color(.textBackgroundColor)
            VStack(spacing: 20) {
                Image(systemName: document.diagramType.systemImage)
                    .font(.system(size: 52, weight: .thin))
                    .foregroundStyle(.quaternary)
                Text("Edit the diagram or press Render")
                    .font(.subheadline)
                    .foregroundStyle(.tertiary)
            }
        }
    }

    // MARK: - Error panel

    private func errorPanel(message: String, lintIssues: [LintIssue]) -> some View {
        ZStack {
            Color(.textBackgroundColor)
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {

                    Label("Render failed", systemImage: "xmark.circle.fill")
                        .font(.title3.weight(.semibold))
                        .foregroundStyle(.red)

                    Text("Diagram could not be rendered. Review issues below.")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)

                    HStack(alignment: .top, spacing: 12) {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Renderer Error")
                                .font(.caption.weight(.semibold))
                                .foregroundStyle(.secondary)

                            Text(message)
                                .font(.system(.body, design: .monospaced))
                                .foregroundStyle(.primary)
                                .textSelection(.enabled)
                                .fixedSize(horizontal: false, vertical: true)
                                .padding(12)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .background(
                                    Color(.controlBackgroundColor),
                                    in: RoundedRectangle(cornerRadius: 8)
                                )
                        }

                        LintPanel(
                            issues: lintIssues,
                            title: "Lint Issues",
                            emptyMessage: "No lint issues found"
                        )
                        .clipShape(RoundedRectangle(cornerRadius: 8))
                    }

                    Button("Retry") {
                        scheduleRender(immediate: true)
                    }
                    .buttonStyle(.bordered)
                }
                .padding(20)
            }
        }
    }

    // MARK: - Render scheduling

    @MainActor
    private func scheduleRender(immediate: Bool = false) {
        renderTask?.cancel()
        renderTask = Task { @MainActor in

            // Debounce — skip on immediate requests (manual Render button press).
            if !immediate {
                do {
                    try await Task.sleep(nanoseconds: debounce)
                } catch {
                    return  // Cancelled by a subsequent edit.
                }
            }

            guard !Task.isCancelled else { return }

            state = .rendering

            // Capture the source on the MainActor before hopping to the render actor.
            let source = document.source

            do {
                let result = try await RenderService.shared.render(source: source)
                let html   = wrapSVG(result.svgString)
                state = .success(
                    html: html,
                    renderer: result.rendererUsed,
                    seconds: result.durationSeconds
                )
            } catch {
                let lintIssues = LintingService.lint(source: source)
                state = .failure(message: error.localizedDescription, lintIssues: lintIssues)
            }
        }
    }

    // MARK: - Export

    @MainActor
    private func beginExport(_ format: ExportFormat) {
        let source = document.source
        guard !source.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }

        let panel = NSSavePanel()
        panel.title = "Export \(format.displayName)"
        panel.nameFieldStringValue = "diagram.\(format.fileExtension)"
        panel.allowedContentTypes = [format.contentType]
        panel.canCreateDirectories = true
        panel.isExtensionHidden = false

        guard panel.runModal() == .OK, let outputURL = panel.url else { return }

        exportTask?.cancel()
        isExporting = true
        exportTask = Task { @MainActor in
            do {
                let result = try await RenderService.shared.export(
                    source: source,
                    to: outputURL,
                    format: format
                )
                isExporting = false
                exportNotice = PreviewNotice(
                    title: "Export complete",
                    message: "\(result.format.displayName) saved to \(result.outputURL.path)\n\nRendered with \(result.rendererUsed) in \(String(format: "%.1f", result.durationSeconds))s."
                )
            } catch {
                isExporting = false
                exportNotice = PreviewNotice(
                    title: "Export failed",
                    message: error.localizedDescription
                )
            }
        }
    }

    // MARK: - SVG → HTML wrapper

    /// Wraps a raw SVG string in a minimal HTML page so WKWebView renders it
    /// centred, scrollable, and colour-mode aware.
    private func wrapSVG(_ svg: String) -> String {
        """
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8">
        <meta name="color-scheme" content="light dark">
        <style>
          * { margin: 0; padding: 0; box-sizing: border-box; }
          html, body {
            width: 100%;
            height: 100%;
            background: #ffffff;
          }
          body {
            display: flex;
            justify-content: center;
            align-items: flex-start;
            padding: 16px;
            overflow: auto;
          }
          svg {
            max-width: 100%;
            height: auto;
            display: block;
          }
          @media (prefers-color-scheme: dark) {
            body { background: #1e1e1e; }
          }
        </style>
        </head>
        <body>\(svg)</body>
        </html>
        """
    }
}

// MARK: - Preview

#Preview {
    PreviewView(document: .constant(MermaidDocument()))
        .frame(width: 420, height: 520)
}

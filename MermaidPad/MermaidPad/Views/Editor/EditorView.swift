// EditorView.swift
// MermaidPad
//
// Slice 3: editor column with toolbar, validation banner, and text editor.
//
// Layout (top to bottom):
//   EditorToolbar  — diagram type badge + Snippets / Clear / Reset / Render
//   Divider
//   ValidationBanner (conditional) — shown when DiagramValidator finds issues
//   Divider (conditional)
//   TextEditor     — monospaced source editing
//
// Validation runs synchronously on every source change.  It is fast enough
// (~microseconds) that no debounce is needed.  Results are stored locally;
// neither PreviewView nor MainSplitView see the ValidationResult.
//
// The `onRenderRequested` closure is called when the user presses Render in
// the toolbar.  MainSplitView wires this to a UUID toggle that PreviewView
// observes, triggering an immediate render.

import SwiftUI

struct EditorView: View {

    @Binding var document: MermaidDocument
    var onRenderRequested: () -> Void
    var onNewFromTemplate: () -> Void

    @State private var validationResult: ValidationResult = .valid
    @State private var lintIssues: [LintIssue] = []
    @State private var lintTask: Task<Void, Never>?

    private let lintDebounce: UInt64 = 300_000_000

    // MARK: - Body

    var body: some View {
        VStack(spacing: 0) {

            EditorToolbar(
                diagramType:     document.diagramType,
                onRender:        onRenderRequested,
                onNewFromTemplate: onNewFromTemplate,
                onReset:         resetToSample,
                onClear:         clearSource,
                onInsertSnippet: insertSnippet
            )

            Divider()

            // Validation banner — rendered only when there are issues.
            if !validationResult.isEmpty {
                ValidationBanner(result: validationResult)
                Divider()
            }

            // TextEditor fills the remaining space.
            TextEditor(text: sourceBinding)
                .font(.system(.body, design: .monospaced))
                .scrollContentBackground(.hidden)
                .background(Color(.textBackgroundColor))
                .padding(.horizontal, 4)

            Divider()

            LintPanel(issues: lintIssues)
        }
        .navigationTitle("Editor")
        .navigationSubtitle(document.diagramType.displayName)
        .onAppear {
            validate()
            scheduleLint(immediate: true)
        }
        .onChange(of: document.source) { _, _ in
            validate()
            scheduleLint()
        }
        .onDisappear {
            lintTask?.cancel()
        }
    }

    // MARK: - Validation

    private func validate() {
        validationResult = DiagramValidator.validate(source: document.source)
    }

    @MainActor
    private func scheduleLint(immediate: Bool = false) {
        lintTask?.cancel()
        let source = document.source

        lintTask = Task { @MainActor in
            if !immediate {
                do {
                    try await Task.sleep(nanoseconds: lintDebounce)
                } catch {
                    return
                }
            }

            guard !Task.isCancelled else { return }
            lintIssues = LintingService.lint(source: source)
        }
    }

    // MARK: - Toolbar actions

    private func resetToSample() {
        document.source = MermaidDocument.defaultSource
        document.markUpdated()
    }

    private func clearSource() {
        document.source = ""
        document.markUpdated()
    }

    private func insertSnippet(_ source: String) {
        let trimmedSnippet = source.trimmingCharacters(in: .newlines)
        guard !trimmedSnippet.isEmpty else { return }

        if document.source.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            document.source = trimmedSnippet
            document.markUpdated()
            return
        }

        document.source = document.source.trimmingCharacters(in: .newlines)
            + "\n\n"
            + trimmedSnippet
        document.markUpdated()
    }

    private var sourceBinding: Binding<String> {
        Binding(
            get: { document.source },
            set: { value in
                document.source = value
                document.markUpdated()
            }
        )
    }
}

// MARK: - Preview

#Preview {
    EditorView(
        document: .constant(MermaidDocument()),
        onRenderRequested: {},
        onNewFromTemplate: {}
    )
        .frame(width: 500, height: 600)
}

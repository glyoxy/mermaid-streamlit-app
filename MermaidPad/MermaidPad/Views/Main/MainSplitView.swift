// MainSplitView.swift
// MermaidPad
//
// Three-column NavigationSplitView:
//   Sidebar  │  Editor  │  Preview + Inspector
//
// The binding to MermaidDocument flows top-down.  No extra @State layer is
// introduced here — document is the single source of truth for source text.
//
// Column width ideals are sized for a 1280-pt window (MacBook Air 13"):
//   sidebar 180 + editor 380 + detail 600 = 1160 pt — leaves 120 pt headroom.
// The window toolbar always shows a Render button so it remains reachable
// even if the editor column has been dragged too narrow to show EditorToolbar.

import SwiftUI

struct MainSplitView: View {

    @Binding var document: MermaidDocument

    @State private var columnVisibility: NavigationSplitViewVisibility = .all
    @State private var renderRequestID = UUID()
    @State private var showingTemplateGallery = false
    private let templates = TemplateService.builtInTemplates()

    var body: some View {
        NavigationSplitView(columnVisibility: $columnVisibility) {

            // ── Sidebar ────────────────────────────────────────────────────
            SidebarView(document: $document)
                .navigationSplitViewColumnWidth(min: 160, ideal: 180, max: 260)

        } content: {

            // ── Editor ─────────────────────────────────────────────────────
            EditorView(
                document: $document,
                onRenderRequested: { renderRequestID = UUID() },
                onNewFromTemplate: { showingTemplateGallery = true }
            )
            .navigationSplitViewColumnWidth(min: 280, ideal: 380)

        } detail: {

            // ── Preview + Inspector ────────────────────────────────────────
            HSplitView {
                PreviewView(document: $document, renderRequestID: renderRequestID)
                    .frame(minWidth: 240, idealWidth: 360)

                MetadataInspectorView(document: $document)
                    .frame(minWidth: 220, idealWidth: 260, maxWidth: 300)
            }
            .navigationSplitViewColumnWidth(min: 480, ideal: 620)

        }
        .navigationTitle("")
        // ── Window toolbar ──────────────────────────────────────────────────
        // Render is surfaced here as a reliable fallback: if the user has
        // dragged the editor column too narrow for EditorToolbar to be visible,
        // this button is always accessible in the window chrome.
        .toolbar {
            ToolbarItem(placement: .primaryAction) {
                Button {
                    renderRequestID = UUID()
                } label: {
                    Label("Render", systemImage: "play.fill")
                }
                .help("Render diagram (⌘R)")
            }
            ToolbarItem(placement: .primaryAction) {
                Button {
                    showingTemplateGallery = true
                } label: {
                    Label("Templates", systemImage: "doc.text.magnifyingglass")
                }
                .help("Open template gallery")
            }
            ToolbarItem(placement: .status) {
                Text(document.diagramType.displayName)
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: .resetEditorLayout)) { _ in
            columnVisibility = .all
        }
        .sheet(isPresented: $showingTemplateGallery) {
            TemplateGalleryView(templates: templates) { template in
                document.source = template.mermaidSource
                document.markUpdated()
                renderRequestID = UUID()
            }
        }
    }
}

#Preview {
    MainSplitView(document: .constant(MermaidDocument()))
        .frame(width: 1100, height: 700)
}

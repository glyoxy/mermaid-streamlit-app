// MainSplitView.swift
// MermaidPad
//
// Three-column NavigationSplitView:
//   Sidebar  │  Editor  │  Preview
//
// The binding to MermaidDocument flows top-down.  No extra @State layer is
// introduced here — document is the single source of truth for source text.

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
                .navigationSplitViewColumnWidth(min: 160, ideal: 200, max: 280)

        } content: {

            // ── Editor ─────────────────────────────────────────────────────
            EditorView(
                document: $document,
                onRenderRequested: { renderRequestID = UUID() },
                onNewFromTemplate: { showingTemplateGallery = true }
            )
                .navigationSplitViewColumnWidth(min: 300, ideal: 480)

        } detail: {

            // ── Preview ────────────────────────────────────────────────────
            PreviewView(document: $document, renderRequestID: renderRequestID)
                .navigationSplitViewColumnWidth(min: 260, ideal: 420)

        }
        .navigationTitle("")   // title managed per-column
        .sheet(isPresented: $showingTemplateGallery) {
            TemplateGalleryView(templates: templates) { template in
                document.source = template.mermaidSource
                renderRequestID = UUID()
            }
        }
    }
}

#Preview {
    MainSplitView(document: .constant(MermaidDocument()))
        .frame(width: 1100, height: 700)
}

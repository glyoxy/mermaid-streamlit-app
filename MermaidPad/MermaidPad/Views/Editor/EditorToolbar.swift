// EditorToolbar.swift
// MermaidPad
//
// Slice 3: editor toolbar with Render, Reset, Clear and Snippets actions.
// All actions are delivered as closures so this view is fully passive —
// it has no knowledge of parent state and can be tested in isolation.

import SwiftUI

struct EditorToolbar: View {

    // ── Inputs ───────────────────────────────────────────────────────────────
    let diagramType:     DiagramType
    let onRender:        () -> Void
    let onNewFromTemplate: () -> Void
    let onReset:         () -> Void
    let onClear:         () -> Void
    let onInsertSnippet: (String) -> Void

    @State private var showingSnippets = false

    // MARK: - Body

    var body: some View {
        HStack(spacing: 8) {

            // Diagram type badge — leftmost, acts as a visual anchor.
            Label(diagramType.displayName, systemImage: diagramType.systemImage)
                .font(.caption.weight(.medium))
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(Color.accentColor.opacity(0.12), in: Capsule())
                .foregroundStyle(Color.accentColor)

            Spacer()

            Button {
                onNewFromTemplate()
            } label: {
                Label("Templates", systemImage: "square.grid.2x2")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.bordered)
            .help("Create from template")

            // ── Snippets ─────────────────────────────────────────────────────
            Button {
                showingSnippets.toggle()
            } label: {
                Label("Snippets", systemImage: "text.badge.plus")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.bordered)
            .help("Insert a starter template")
            .popover(isPresented: $showingSnippets, arrowEdge: .bottom) {
                SnippetPanel { source in
                    showingSnippets = false
                    onInsertSnippet(source)
                }
            }

            Divider().frame(height: 16)

            // ── Destructive actions ───────────────────────────────────────────
            Button(role: .destructive) {
                onClear()
            } label: {
                Image(systemName: "trash")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.bordered)
            .help("Clear editor")

            Button {
                onReset()
            } label: {
                Image(systemName: "arrow.counterclockwise")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.bordered)
            .help("Reset to sample diagram")

            Divider().frame(height: 16)

            // ── Render ────────────────────────────────────────────────────────
            Button {
                onRender()
            } label: {
                Label("Render", systemImage: "play.fill")
                    .font(.caption.weight(.medium))
            }
            .buttonStyle(.borderedProminent)
            .help("Render diagram (⌘R)")
            .keyboardShortcut("r", modifiers: .command)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(.bar)
    }
}

// MARK: - Preview

#Preview {
    EditorToolbar(
        diagramType:     .flowchart,
        onRender:        {},
        onNewFromTemplate: {},
        onReset:         {},
        onClear:         {},
        onInsertSnippet: { _ in }
    )
    .frame(width: 560)
}

// EditorView.swift
// MermaidPad
//
// Plain-text editor for Mermaid source.
// Syntax highlighting and line numbers are deferred to Slice 3.
// The diagram type badge and stats update reactively as the user types,
// because diagramType is a computed property on MermaidDocument.

import SwiftUI

struct EditorView: View {

    @Binding var document: MermaidDocument

    var body: some View {
        VStack(spacing: 0) {

            // ── Toolbar ──────────────────────────────────────────────────────
            HStack(spacing: 12) {
                // Diagram type badge
                Label(
                    document.diagramType.displayName,
                    systemImage: document.diagramType.systemImage
                )
                .font(.caption.weight(.medium))
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(Color.accentColor.opacity(0.12), in: Capsule())
                .foregroundStyle(Color.accentColor)

                Spacer()

                // Stats
                Group {
                    Text("\(document.lineCount) lines")
                    Text("·")
                    Text("\(document.characterCount) chars")
                }
                .font(.caption)
                .foregroundStyle(.secondary)

                // Large-diagram warning
                if document.isLarge {
                    Label("Large", systemImage: "exclamationmark.triangle.fill")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(.orange)
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(.bar)

            Divider()

            // ── Text editor ──────────────────────────────────────────────────
            TextEditor(text: $document.source)
                .font(.system(.body, design: .monospaced))
                .scrollContentBackground(.hidden)
                .background(Color(.textBackgroundColor))
                .padding(.horizontal, 4)
        }
        .navigationTitle("Editor")
        .navigationSubtitle(document.diagramType.displayName)
    }
}

#Preview {
    EditorView(document: .constant(MermaidDocument()))
        .frame(width: 500, height: 600)
}

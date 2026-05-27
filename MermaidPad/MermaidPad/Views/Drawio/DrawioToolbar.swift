// DrawioToolbar.swift
// MermaidPad
//
// Minimal host toolbar shown above the DrawioEditorView.
// Displays a badge identifying the editor mode and provides a future
// Export button placeholder (wired in Slice 4).

import SwiftUI

struct DrawioToolbar: View {

    var body: some View {
        HStack(spacing: 10) {

            // ── Editor badge ──────────────────────────────────────────────
            Label("diagrams.net", systemImage: "rectangle.connected.to.line.below")
                .font(.caption.weight(.medium))
                .foregroundStyle(.secondary)
                .padding(.horizontal, 8)
                .padding(.vertical, 3)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 5))

            Spacer()

            // ── Export (placeholder — Slice 4) ────────────────────────────
            Button {
                // Slice 4: trigger requestExport via DrawioEditorView
            } label: {
                Label("Export", systemImage: "square.and.arrow.up")
                    .font(.caption)
            }
            .buttonStyle(.borderless)
            .disabled(true)
            .help("Export diagram (coming in a future update)")
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 6)
        .background(.bar)
        .overlay(alignment: .bottom) {
            Divider()
        }
    }
}

// MARK: - Preview

#Preview {
    DrawioToolbar()
        .frame(width: 600)
}

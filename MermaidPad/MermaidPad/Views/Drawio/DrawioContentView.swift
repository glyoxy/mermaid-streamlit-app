// DrawioContentView.swift
// MermaidPad
//
// Root view for the diagrams.net document window.
// Composes DrawioToolbar + DrawioEditorView and wires the document binding.

import SwiftUI

struct DrawioContentView: View {

    @Binding var document: DrawioDocument

    var body: some View {
        VStack(spacing: 0) {
            DrawioToolbar()

            DrawioEditorView(
                xmlContent: $document.xmlContent,
                onSave: { newXML in
                    document.xmlContent = newXML
                }
            )
        }
        .frame(minWidth: 700, minHeight: 500)
    }
}

// MARK: - Preview

#Preview {
    DrawioContentView(
        document: .constant(DrawioDocument())
    )
}

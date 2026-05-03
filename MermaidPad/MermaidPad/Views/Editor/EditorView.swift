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
            TextEditor(text: $document.source)
                .font(.system(.body, design: .monospaced))
                .scrollContentBackground(.hidden)
                .background(Color(.textBackgroundColor))
                .padding(.horizontal, 4)
        }
        .navigationTitle("Editor")
        .navigationSubtitle(document.diagramType.displayName)
        .onAppear {
            validate()
        }
        .onChange(of: document.source) { _, _ in
            validate()
        }
    }

    // MARK: - Validation

    private func validate() {
        validationResult = DiagramValidator.validate(source: document.source)
    }

    // MARK: - Toolbar actions

    private func resetToSample() {
        document.source = MermaidDocument.defaultSource
    }

    private func clearSource() {
        document.source = ""
    }

    private func insertSnippet(_ source: String) {
        let trimmedSnippet = source.trimmingCharacters(in: .newlines)
        guard !trimmedSnippet.isEmpty else { return }

        if document.source.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            document.source = trimmedSnippet
            return
        }

        document.source = document.source.trimmingCharacters(in: .newlines)
            + "\n\n"
            + trimmedSnippet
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

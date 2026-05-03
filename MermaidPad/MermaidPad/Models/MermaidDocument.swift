// MermaidDocument.swift
// MermaidPad
//
// SwiftUI FileDocument conformance for .mmd / .mermaid files.
// diagramType is intentionally computed (not stored) so it always reflects
// the current source without needing explicit state synchronisation.

import SwiftUI
import UniformTypeIdentifiers

// MARK: - Custom UTType

extension UTType {
    /// com.mermaidpad.mermaid-source — exported in Info.plist so the system
    /// recognises .mmd and .mermaid extensions as belonging to MermaidPad.
    static let mermaidSource = UTType(exportedAs: "com.mermaidpad.mermaid-source")

    /// net.daringfireball.markdown — the de-facto Markdown UTI.  Apple does
    /// not provide a built-in `UTType.markdown` constant, so we declare one
    /// here as an *imported* type (we don't own it).
    static let markdownSource = UTType(importedAs: "net.daringfireball.markdown")
}

// MARK: - MermaidDocument

struct MermaidDocument: FileDocument {

    // ── Default content ──────────────────────────────────────────────────────

    static let defaultSource = """
    graph TD
        A[Open MermaidPad] --> B[Write Mermaid source]
        B --> C{Valid syntax?}
        C -->|Yes| D[Render diagram]
        C -->|No| E[Show error]
        D --> F[Export SVG / PNG / PDF]
        E --> B
    """

    // ── Stored state ─────────────────────────────────────────────────────────

    var source: String

    // ── Computed helpers ─────────────────────────────────────────────────────

    /// Diagram type derived from the first non-blank source line.
    /// Updated automatically whenever `source` changes.
    var diagramType: DiagramType {
        DiagramType.detect(from: source)
    }

    var lineCount: Int {
        source.components(separatedBy: .newlines).count
    }

    var characterCount: Int {
        source.count
    }

    /// True when the document is large enough to warrant a performance warning.
    /// Thresholds match the Python validation rules in app/validation.py:
    ///   - source > 500 lines triggers the "large diagram" warning
    ///   - character count > 12 000 is a conservative proxy for that
    var isLarge: Bool {
        lineCount > 500 || characterCount > 12_000
    }

    // ── FileDocument ─────────────────────────────────────────────────────────

    static var readableContentTypes: [UTType] {
        [.mermaidSource, .plainText, .markdownSource]
    }

    static var writableContentTypes: [UTType] {
        [.mermaidSource, .plainText]
    }

    init(source: String = defaultSource) {
        self.source = source
    }

    init(configuration: ReadConfiguration) throws {
        guard
            let data = configuration.file.regularFileContents,
            let text = String(data: data, encoding: .utf8)
        else {
            throw CocoaError(.fileReadCorruptFile)
        }
        self.source = text
    }

    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        let data = source.data(using: .utf8) ?? Data()
        return FileWrapper(regularFileWithContents: data)
    }
}

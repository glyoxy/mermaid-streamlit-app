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

    private static let metadataMarker = "%% MermaidPad-Metadata: "

    private struct PersistedDocument: Codable {
        var metadata: DiagramMetadata
        var notes: String
    }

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
    var metadata: DiagramMetadata
    var notes: String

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

    init(
        source: String = defaultSource,
        metadata: DiagramMetadata = DiagramMetadata(),
        notes: String = ""
    ) {
        self.source = source
        self.metadata = metadata
        self.metadata.diagramType = DiagramType.detect(from: source)
        self.notes = notes
    }

    init(configuration: ReadConfiguration) throws {
        guard
            let data = configuration.file.regularFileContents,
            let text = String(data: data, encoding: .utf8)
        else {
            throw CocoaError(.fileReadCorruptFile)
        }

        let decoded = MermaidDocument.decodePersistedText(text)
        self.source = decoded.source
        self.metadata = decoded.metadata
        self.metadata.diagramType = DiagramType.detect(from: decoded.source)
        self.notes = decoded.notes
    }

    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        let data = MermaidDocument.encodePersistedText(
            source: source,
            metadata: metadataForPersistence(),
            notes: notes
        ).data(using: .utf8) ?? Data()
        return FileWrapper(regularFileWithContents: data)
    }

    mutating func markUpdated() {
        metadata.updatedAt = Date()
        metadata.diagramType = diagramType
    }

    static func encodePersistedText(
        source: String,
        metadata: DiagramMetadata,
        notes: String
    ) -> String {
        let payload = PersistedDocument(metadata: metadata, notes: notes)
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601

        guard
            let data = try? encoder.encode(payload),
            !data.isEmpty
        else {
            return source
        }

        return "\(metadataMarker)\(data.base64EncodedString())\n\(source)"
    }

    static func decodePersistedText(_ text: String) -> (source: String, metadata: DiagramMetadata, notes: String) {
        var metadata = DiagramMetadata()
        metadata.diagramType = DiagramType.detect(from: text)

        guard
            let firstLine = text.components(separatedBy: .newlines).first,
            firstLine.hasPrefix(metadataMarker)
        else {
            return (text, metadata, "")
        }

        let encoded = String(firstLine.dropFirst(metadataMarker.count))
        let remainingSource = text
            .components(separatedBy: .newlines)
            .dropFirst()
            .joined(separator: "\n")

        guard
            let base64Data = Data(base64Encoded: encoded),
            let json = String(data: base64Data, encoding: .utf8)?.data(using: .utf8)
        else {
            return (remainingSource, metadata, "")
        }

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        guard let payload = try? decoder.decode(PersistedDocument.self, from: json) else {
            return (remainingSource, metadata, "")
        }

        return (remainingSource, payload.metadata, payload.notes)
    }

    private func metadataForPersistence() -> DiagramMetadata {
        var copy = metadata
        copy.diagramType = diagramType
        return copy
    }
}

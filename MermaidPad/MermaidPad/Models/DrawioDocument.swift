// DrawioDocument.swift
// MermaidPad
//
// FileDocument for diagrams.net (.drawio) files.
//
// The canonical editable format is the raw mxGraph XML string that
// diagrams.net produces. The document simply stores this string and
// hands it to DrawioEditorView for visual editing.
//
// Supported read types: .drawioFormat (.drawio extension)
// Supported write types: .drawioFormat only — we do not downgrade to .xml
// because bare .xml is ambiguous; users should save as .drawio.

import SwiftUI
import UniformTypeIdentifiers

// MARK: - UTType

extension UTType {
    /// com.mermaidpad.drawio-diagram — exported in Info.plist so the system
    /// recognises .drawio files as belonging to MermaidPad.
    static let drawioFormat = UTType(exportedAs: "com.mermaidpad.drawio-diagram",
                                     conformingTo: .xml)
}

// MARK: - DrawioDocument

struct DrawioDocument: FileDocument {

    // ── Default content ───────────────────────────────────────────────────

    /// Minimal valid mxGraph XML — a blank canvas with two default cells.
    static let defaultXML = """
    <mxGraphModel>
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
      </root>
    </mxGraphModel>
    """

    // ── Stored state ──────────────────────────────────────────────────────

    /// Raw mxGraph XML received from / sent to diagrams.net.
    var xmlContent: String

    // ── FileDocument ──────────────────────────────────────────────────────

    static var readableContentTypes: [UTType] { [.drawioFormat] }
    static var writableContentTypes: [UTType] { [.drawioFormat] }

    init(xmlContent: String = defaultXML) {
        self.xmlContent = xmlContent
    }

    init(configuration: ReadConfiguration) throws {
        guard
            let data = configuration.file.regularFileContents,
            let text = String(data: data, encoding: .utf8)
        else {
            throw CocoaError(.fileReadCorruptFile)
        }
        self.xmlContent = text
    }

    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        let data = xmlContent.data(using: .utf8) ?? Data()
        return FileWrapper(regularFileWithContents: data)
    }

    // ── Helpers ───────────────────────────────────────────────────────────

    /// Returns true when the XML looks like a non-empty diagrams.net document.
    var isValidXML: Bool {
        let trimmed = xmlContent.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.contains("<mxGraphModel") || trimmed.contains("<mxfile")
    }
}

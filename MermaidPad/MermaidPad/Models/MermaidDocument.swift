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

    /// com.mermaidpad.workspace — JSON workspace containing multiple diagrams.
    static let mermaidWorkspace = UTType(exportedAs: "com.mermaidpad.workspace")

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
    var workspace: MermaidWorkspace?
    var activeDiagramID: UUID?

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

    var isWorkspace: Bool {
        workspace != nil
    }

    // ── FileDocument ─────────────────────────────────────────────────────────

    static var readableContentTypes: [UTType] {
        [.mermaidWorkspace, .mermaidSource, .plainText, .markdownSource]
    }

    static var writableContentTypes: [UTType] {
        [.mermaidWorkspace, .mermaidSource, .plainText]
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
        self.workspace = nil
        self.activeDiagramID = nil
    }

    init(workspace: MermaidWorkspace, activeDiagramID: UUID? = nil) {
        var resolvedWorkspace = workspace
        if resolvedWorkspace.diagrams.isEmpty {
            resolvedWorkspace.addDiagram(WorkspaceDiagram())
        }

        let activeID = activeDiagramID ?? resolvedWorkspace.diagrams.first?.id
        let active = resolvedWorkspace.diagrams.first { $0.id == activeID } ?? resolvedWorkspace.diagrams[0]

        self.source = active.source
        self.metadata = active.metadata
        self.metadata.diagramType = DiagramType.detect(from: active.source)
        self.notes = active.notes
        self.workspace = resolvedWorkspace
        self.activeDiagramID = active.id
    }

    init(configuration: ReadConfiguration) throws {
        guard
            let data = configuration.file.regularFileContents,
            let text = String(data: data, encoding: .utf8)
        else {
            throw CocoaError(.fileReadCorruptFile)
        }

        if let decodedWorkspace = MermaidDocument.decodeWorkspaceText(text) {
            // Inline the workspace-init logic — Swift prohibits mixing self.init(…)
            // delegation with direct property assignment in sibling branches.
            var resolvedWorkspace = decodedWorkspace
            if resolvedWorkspace.diagrams.isEmpty {
                resolvedWorkspace.addDiagram(WorkspaceDiagram())
            }
            let activeID = resolvedWorkspace.diagrams.first?.id
            let active   = resolvedWorkspace.diagrams.first { $0.id == activeID }
                        ?? resolvedWorkspace.diagrams[0]
            self.source          = active.source
            self.metadata        = active.metadata
            self.metadata.diagramType = DiagramType.detect(from: active.source)
            self.notes           = active.notes
            self.workspace       = resolvedWorkspace
            self.activeDiagramID = active.id
        } else {
            let decoded = MermaidDocument.decodePersistedText(text)
            self.source          = decoded.source
            self.metadata        = decoded.metadata
            self.metadata.diagramType = DiagramType.detect(from: decoded.source)
            self.notes           = decoded.notes
            self.workspace       = nil
            self.activeDiagramID = nil
        }
    }

    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        let data: Data
        if let workspace {
            data = MermaidDocument.encodeWorkspace(workspaceForPersistence(workspace)) ?? Data()
        } else {
            data = MermaidDocument.encodePersistedText(
                source: source,
                metadata: metadataForPersistence(),
                notes: notes
            ).data(using: .utf8) ?? Data()
        }
        return FileWrapper(regularFileWithContents: data)
    }

    mutating func markUpdated() {
        metadata.updatedAt = Date()
        metadata.diagramType = diagramType
        syncActiveDiagram()
        workspace?.updatedAt = Date()
    }

    mutating func createWorkspace() {
        guard workspace == nil else { return }

        let diagram = WorkspaceDiagram(
            source: source,
            metadata: metadataForPersistence(),
            notes: notes
        )
        workspace = MermaidWorkspace(
            name: metadata.title.isEmpty ? "Untitled Workspace" : metadata.title,
            description: metadata.description,
            diagrams: [diagram]
        )
        activeDiagramID = diagram.id
    }

    mutating func addDiagramToWorkspace() {
        if workspace == nil {
            createWorkspace()
        } else {
            syncActiveDiagram()
        }

        var newMetadata = DiagramMetadata(title: "Untitled Diagram")
        newMetadata.diagramType = .flowchart
        let diagram = WorkspaceDiagram(
            source: MermaidDocument.defaultSource,
            metadata: newMetadata,
            notes: ""
        )
        workspace?.addDiagram(diagram)
        loadDiagram(diagram)
    }

    mutating func selectDiagram(id: UUID) {
        guard let diagram = workspace?.diagrams.first(where: { $0.id == id }) else { return }
        syncActiveDiagram()
        loadDiagram(diagram)
    }

    mutating func renameDiagram(id: UUID, title: String) {
        syncActiveDiagram()
        guard
            var workspace,
            let index = workspace.diagrams.firstIndex(where: { $0.id == id })
        else { return }

        workspace.diagrams[index].metadata.title = title
        workspace.diagrams[index].metadata.updatedAt = Date()
        workspace.updatedAt = Date()
        self.workspace = workspace

        if id == activeDiagramID {
            metadata.title = title
            metadata.updatedAt = workspace.diagrams[index].metadata.updatedAt
        }
    }

    mutating func deleteDiagram(id: UUID) {
        syncActiveDiagram()
        guard var workspace else { return }
        workspace.removeDiagram(id: id)

        if workspace.diagrams.isEmpty {
            let fallback = WorkspaceDiagram()
            workspace.addDiagram(fallback)
        }

        self.workspace = workspace

        if id == activeDiagramID || activeDiagramID == nil {
            loadDiagram(workspace.diagrams[0])
        }
    }

    mutating func addRelatedDiagramID(_ id: UUID) {
        guard !metadata.relatedDiagramIDs.contains(id) else { return }
        metadata.relatedDiagramIDs.append(id)
        markUpdated()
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

    static func encodeWorkspace(_ workspace: MermaidWorkspace) -> Data? {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return try? encoder.encode(workspace)
    }

    static func decodeWorkspaceText(_ text: String) -> MermaidWorkspace? {
        guard let data = text.data(using: .utf8) else { return nil }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try? decoder.decode(MermaidWorkspace.self, from: data)
    }

    private func metadataForPersistence() -> DiagramMetadata {
        var copy = metadata
        copy.diagramType = diagramType
        return copy
    }

    private mutating func syncActiveDiagram() {
        guard
            var workspace,
            let activeDiagramID,
            let index = workspace.diagrams.firstIndex(where: { $0.id == activeDiagramID })
        else { return }

        workspace.diagrams[index].source = source
        workspace.diagrams[index].metadata = metadataForPersistence()
        workspace.diagrams[index].notes = notes
        self.workspace = workspace
    }

    private mutating func loadDiagram(_ diagram: WorkspaceDiagram) {
        source = diagram.source
        metadata = diagram.metadata
        metadata.diagramType = DiagramType.detect(from: diagram.source)
        notes = diagram.notes
        activeDiagramID = diagram.id
    }

    private func workspaceForPersistence(_ workspace: MermaidWorkspace) -> MermaidWorkspace {
        guard
            let activeDiagramID,
            let index = workspace.diagrams.firstIndex(where: { $0.id == activeDiagramID })
        else { return workspace }

        var copy = workspace
        copy.diagrams[index].source = source
        copy.diagrams[index].metadata = metadataForPersistence()
        copy.diagrams[index].notes = notes
        return copy
    }
}

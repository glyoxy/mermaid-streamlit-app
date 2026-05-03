// MermaidWorkspace.swift
// MermaidPad
//
// Lightweight project container for related Mermaid diagrams.

import Foundation

struct WorkspaceDiagram: Identifiable, Codable, Equatable {
    var id: UUID
    var source: String
    var metadata: DiagramMetadata
    var notes: String

    init(
        id: UUID = UUID(),
        source: String = MermaidDocument.defaultSource,
        metadata: DiagramMetadata = DiagramMetadata(),
        notes: String = ""
    ) {
        self.id = id
        self.source = source
        self.metadata = metadata
        self.metadata.diagramType = DiagramType.detect(from: source)
        self.notes = notes
    }
}

struct MermaidWorkspace: Identifiable, Codable, Equatable {
    var id: UUID
    var name: String
    var description: String
    var diagrams: [WorkspaceDiagram]
    var createdAt: Date
    var updatedAt: Date

    init(
        id: UUID = UUID(),
        name: String = "Untitled Workspace",
        description: String = "",
        diagrams: [WorkspaceDiagram] = [],
        createdAt: Date = Date(),
        updatedAt: Date = Date()
    ) {
        self.id = id
        self.name = name
        self.description = description
        self.diagrams = diagrams
        self.createdAt = createdAt
        self.updatedAt = updatedAt
    }

    func filteredDiagrams(query: String) -> [WorkspaceDiagram] {
        let trimmed = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard !trimmed.isEmpty else { return diagrams }

        return diagrams.filter { diagram in
            let haystack = (
                [
                    diagram.metadata.title,
                    diagram.metadata.description,
                    diagram.metadata.diagramType.displayName,
                    diagram.metadata.author,
                    diagram.source
                ] + diagram.metadata.tags
            )
            .joined(separator: " ")
            .lowercased()

            return haystack.contains(trimmed)
        }
    }

    mutating func addDiagram(_ diagram: WorkspaceDiagram) {
        diagrams.append(diagram)
        updatedAt = Date()
    }

    mutating func removeDiagram(id: UUID) {
        diagrams.removeAll { $0.id == id }
        updatedAt = Date()
    }

    mutating func replaceDiagram(_ diagram: WorkspaceDiagram) {
        guard let index = diagrams.firstIndex(where: { $0.id == diagram.id }) else { return }
        diagrams[index] = diagram
        updatedAt = Date()
    }
}

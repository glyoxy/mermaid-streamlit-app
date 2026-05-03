// DiagramMetadata.swift
// MermaidPad
//
// Lightweight metadata persisted with a Mermaid document.

import Foundation

struct DiagramMetadata: Codable, Equatable {
    var title: String
    var description: String
    var tags: [String]
    var diagramType: DiagramType
    var author: String
    var createdAt: Date
    var updatedAt: Date

    init(
        title: String = "Untitled",
        description: String = "",
        tags: [String] = [],
        diagramType: DiagramType = .unknown,
        author: String = "",
        createdAt: Date = Date(),
        updatedAt: Date = Date()
    ) {
        self.title = title
        self.description = description
        self.tags = tags
        self.diagramType = diagramType
        self.author = author
        self.createdAt = createdAt
        self.updatedAt = updatedAt
    }

    var tagText: String {
        get { tags.joined(separator: ", ") }
        set {
            tags = newValue
                .split(separator: ",")
                .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
                .filter { !$0.isEmpty }
        }
    }
}

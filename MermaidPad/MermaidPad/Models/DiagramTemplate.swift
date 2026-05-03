// DiagramTemplate.swift
// MermaidPad
//
// Built-in Mermaid starter templates used by the template gallery.

import Foundation

struct DiagramTemplate: Identifiable, Equatable {
    let id: String
    let name: String
    let diagramType: DiagramType
    let description: String
    let tags: [String]
    let mermaidSource: String
}

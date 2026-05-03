// DiagramType.swift
// MermaidPad
//
// Mirrors the Python MermaidType enum in app/diagram/types.py exactly.
// Keep both in sync when adding new diagram types.

import Foundation

/// All diagram types that Mermaid supports, in the same order as the Python
/// `MermaidType` enum.  `detect(from:)` inspects the first non-blank line and
/// returns the most specific match.
enum DiagramType: String, CaseIterable, Identifiable, Codable {
    // ── Core types ──────────────────────────────────────────────────────────
    case unknown      = "unknown"
    case flowchart    = "flowchart"
    case sequence     = "sequence"
    case classDiagram = "class"
    case stateDiagram = "state"
    case er           = "er"
    case gantt        = "gantt"
    case pie          = "pie"
    case journey      = "journey"
    case timeline     = "timeline"
    case mindmap      = "mindmap"
    case quadrant     = "quadrant"
    case sankey       = "sankey"
    case requirement  = "requirement"
    case c4           = "c4"
    case kanban       = "kanban"
    case packet       = "packet"
    case gitgraph     = "gitgraph"
    case block        = "block"
    case architecture = "architecture"
    case radar        = "radar"
    case xychart      = "xychart"

    var id: String { rawValue }

    // ── Display metadata ─────────────────────────────────────────────────────

    var displayName: String {
        switch self {
        case .unknown:      return "Unknown"
        case .flowchart:    return "Flowchart"
        case .sequence:     return "Sequence"
        case .classDiagram: return "Class"
        case .stateDiagram: return "State"
        case .er:           return "Entity Relationship"
        case .gantt:        return "Gantt"
        case .pie:          return "Pie Chart"
        case .journey:      return "User Journey"
        case .timeline:     return "Timeline"
        case .mindmap:      return "Mind Map"
        case .quadrant:     return "Quadrant"
        case .sankey:       return "Sankey"
        case .requirement:  return "Requirement"
        case .c4:           return "C4"
        case .kanban:       return "Kanban"
        case .packet:       return "Packet"
        case .gitgraph:     return "Git Graph"
        case .block:        return "Block"
        case .architecture: return "Architecture"
        case .radar:        return "Radar"
        case .xychart:      return "XY Chart"
        }
    }

    /// SF Symbol name used in sidebar badges and toolbar labels.
    var systemImage: String {
        switch self {
        case .unknown:      return "questionmark.circle"
        case .flowchart:    return "arrow.triangle.branch"
        case .sequence:     return "arrow.left.arrow.right"
        case .classDiagram: return "rectangle.3.group"
        case .stateDiagram: return "circle.dotted.circle"
        case .er:           return "cylinder.split.1x2"
        case .gantt:        return "chart.bar.xaxis"
        case .pie:          return "chart.pie"
        case .journey:      return "figure.walk"
        case .timeline:     return "timeline.selection"
        case .mindmap:      return "brain"
        case .quadrant:     return "chart.dots.scatter"
        case .sankey:       return "arrow.triangle.merge"
        case .requirement:  return "checklist"
        case .c4:           return "building.2"
        case .kanban:       return "square.stack.3d.up"
        case .packet:       return "network"
        case .gitgraph:     return "point.topleft.down.to.point.bottomright.curvepath"
        case .block:        return "square.grid.3x3"
        case .architecture: return "server.rack"
        case .radar:        return "dot.radiowaves.left.and.right"
        case .xychart:      return "chart.xyaxis.line"
        }
    }

    // ── Detection ────────────────────────────────────────────────────────────

    /// Detect the diagram type from Mermaid source text.
    ///
    /// Strategy: examine the first non-blank line (lowercased, stripped) and
    /// match against known prefixes.  This mirrors the Python
    /// `detect_diagram_type()` logic in `app/diagram/types.py`.
    static func detect(from source: String) -> DiagramType {
        let firstLine = source
            .components(separatedBy: .newlines)
            .first(where: { !$0.trimmingCharacters(in: .whitespaces).isEmpty })?
            .trimmingCharacters(in: .whitespaces)
            .lowercased() ?? ""

        // Strip whitespace so "sequenceDiagram" and "sequencediagram" both match.
        let stripped = firstLine.replacingOccurrences(of: " ", with: "")

        if stripped.hasPrefix("graph") || stripped.hasPrefix("flowchart") {
            return .flowchart
        }
        if stripped.hasPrefix("sequencediagram") {
            return .sequence
        }
        if stripped.hasPrefix("classdiagram") {
            return .classDiagram
        }
        if stripped.hasPrefix("statediagram") {
            return .stateDiagram
        }
        if stripped.hasPrefix("erdiagram") {
            return .er
        }
        if stripped.hasPrefix("gantt") {
            return .gantt
        }
        if stripped.hasPrefix("pie") {
            return .pie
        }
        if stripped.hasPrefix("journey") {
            return .journey
        }
        if stripped.hasPrefix("timeline") {
            return .timeline
        }
        if stripped.hasPrefix("mindmap") {
            return .mindmap
        }
        if stripped.hasPrefix("quadrantchart") {
            return .quadrant
        }
        if stripped.hasPrefix("sankey-beta") || stripped.hasPrefix("sankey") {
            return .sankey
        }
        if stripped.hasPrefix("requirementdiagram") {
            return .requirement
        }
        if stripped.hasPrefix("c4context") || stripped.hasPrefix("c4container")
            || stripped.hasPrefix("c4component") || stripped.hasPrefix("c4dynamic")
            || stripped.hasPrefix("c4deployment") {
            return .c4
        }
        if stripped.hasPrefix("kanban") {
            return .kanban
        }
        if stripped.hasPrefix("packet-beta") || stripped.hasPrefix("packet") {
            return .packet
        }
        if stripped.hasPrefix("gitgraph") {
            return .gitgraph
        }
        if stripped.hasPrefix("block-beta") || stripped.hasPrefix("block") {
            return .block
        }
        if stripped.hasPrefix("architecture-beta") || stripped.hasPrefix("architecture") {
            return .architecture
        }
        if stripped.hasPrefix("radar-beta") || stripped.hasPrefix("radar") {
            return .radar
        }
        if stripped.hasPrefix("xychart-beta") || stripped.hasPrefix("xychart") {
            return .xychart
        }

        return .unknown
    }
}

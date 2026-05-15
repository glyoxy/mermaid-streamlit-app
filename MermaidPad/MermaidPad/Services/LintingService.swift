// LintingService.swift
// MermaidPad
//
// Fast, dependency-free Mermaid linting heuristics. These checks are advisory;
// Mermaid CLI remains the authoritative parser during rendering.

import Foundation

enum LintingService {

    // MARK: - Compiled regexes (static to avoid recompiling on every keystroke)

    private static let orphanArrowRegex = try! NSRegularExpression(
        pattern: #"(-{1,3}>>?|==>|--\||-\.)"#
    )
    private static let duplicateNodeRegex = try! NSRegularExpression(
        pattern: #"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*[\[\(\{]"#
    )

    private static let supportedStarts = [
        "graph",
        "flowchart",
        "sequencediagram",
        "classdiagram",
        "statediagram",
        "erdiagram",
        "gantt",
        "pie",
        "journey",
        "timeline",
        "mindmap",
        "quadrantchart",
        "sankey-beta",
        "sankey",
        "requirementdiagram",
        "c4context",
        "c4container",
        "c4component",
        "c4dynamic",
        "c4deployment",
        "kanban",
        "packet-beta",
        "packet",
        "gitgraph",
        "block-beta",
        "block",
        "architecture-beta",
        "architecture",
        "radar-beta",
        "radar",
        "xychart-beta",
        "xychart"
    ]

    static func lint(source: String) -> [LintIssue] {
        let lines = source.components(separatedBy: .newlines)
        let nonBlank = lines.enumerated().first {
            !$0.element.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }

        guard let first = nonBlank else {
            return [LintIssue(
                id: "empty-document",
                severity: .error,
                message: "Document is empty. Add a Mermaid diagram type such as graph TD or sequenceDiagram.",
                line: nil
            )]
        }

        var issues: [LintIssue] = []
        issues += checkDiagramType(firstLine: first.element, lineNumber: first.offset + 1)
        issues += checkOrphanArrows(lines: lines)
        issues += checkDuplicateNodeIDs(lines: lines)

        issues.sort {
            if $0.severity == $1.severity {
                return ($0.line ?? Int.max) < ($1.line ?? Int.max)
            }
            return $0.severity > $1.severity
        }

        return issues
    }

    private static func checkDiagramType(firstLine: String, lineNumber: Int) -> [LintIssue] {
        let normalized = firstLine
            .trimmingCharacters(in: .whitespacesAndNewlines)
            .lowercased()
            .replacingOccurrences(of: " ", with: "")

        if supportedStarts.contains(where: { normalized.hasPrefix($0) }) {
            return []
        }

        let firstToken = firstLine
            .trimmingCharacters(in: .whitespacesAndNewlines)
            .components(separatedBy: .whitespaces)
            .first ?? ""

        let loweredToken = firstToken.lowercased()
        if loweredToken.contains("diagram") || loweredToken.hasSuffix("-beta") {
            return [LintIssue(
                id: "unsupported-diagram-keyword-\(lineNumber)",
                severity: .error,
                message: "Unsupported or unknown Mermaid diagram keyword \"\(firstToken)\".",
                line: lineNumber
            )]
        }

        return [LintIssue(
            id: "missing-diagram-type-\(lineNumber)",
            severity: .error,
            message: "Missing diagram type. Start with a Mermaid keyword such as graph TD, sequenceDiagram, classDiagram, or erDiagram.",
            line: lineNumber
        )]
    }

    private static func checkOrphanArrows(lines: [String]) -> [LintIssue] {
        var issues: [LintIssue] = []

        for (index, rawLine) in lines.enumerated() {
            let line = stripComment(rawLine).trimmingCharacters(in: .whitespaces)
            guard !line.isEmpty else { continue }

            let range = NSRange(line.startIndex..., in: line)
            guard let match = orphanArrowRegex.firstMatch(in: line, range: range),
                  let matchRange = Range(match.range, in: line)
            else { continue }

            let left = line[..<matchRange.lowerBound].trimmingCharacters(in: .whitespaces)
            let right = line[matchRange.upperBound...].trimmingCharacters(in: .whitespaces)

            if left.isEmpty || right.isEmpty || right.hasPrefix("|") {
                issues.append(LintIssue(
                    id: "orphan-arrow-\(index + 1)",
                    severity: .error,
                    message: "Arrow appears to be missing a source or destination node.",
                    line: index + 1
                ))
            }
        }

        return issues
    }

    private static func checkDuplicateNodeIDs(lines: [String]) -> [LintIssue] {
        var firstSeen: [String: Int] = [:]
        var reported = Set<String>()
        var issues: [LintIssue] = []

        for (index, rawLine) in lines.enumerated() {
            let line = stripComment(rawLine)
            let range = NSRange(line.startIndex..., in: line)
            guard let match = duplicateNodeRegex.firstMatch(in: line, range: range),
                  let idRange = Range(match.range(at: 1), in: line)
            else { continue }

            let nodeID = String(line[idRange])
            if let firstLine = firstSeen[nodeID], !reported.contains(nodeID) {
                reported.insert(nodeID)
                issues.append(LintIssue(
                    id: "duplicate-node-\(nodeID)-\(index + 1)",
                    severity: .warning,
                    message: "Node ID \"\(nodeID)\" is defined more than once. First definition is on line \(firstLine).",
                    line: index + 1
                ))
            } else if firstSeen[nodeID] == nil {
                firstSeen[nodeID] = index + 1
            }
        }

        return issues
    }

    private static func stripComment(_ line: String) -> String {
        guard let range = line.range(of: "%%") else { return line }
        return String(line[line.startIndex..<range.lowerBound])
    }
}

// DiagramValidator.swift
// MermaidPad
//
// Pure, synchronous validation service — no SwiftUI, no async, no I/O.
// Mirrors the core rules from Python app/validation.py (run_validation()).
//
// Each rule is a private static method so it can be exercised in isolation
// by unit tests.  All rules are heuristics; mmdc remains the authoritative
// syntax checker.  Validation issues are advisory and never block rendering.

import Foundation

enum DiagramValidator {

    // MARK: - Compiled regexes (static to avoid recompiling on every keystroke)

    /// Bare `->` not preceded by `-` and not followed by `>`.
    private static let malformedArrowRegex = try! NSRegularExpression(
        pattern: "(?<!-)\\->(?!>)"
    )

    /// Word characters immediately followed by `[`, `(`, or `{` — node heuristic.
    private static let nodePatternRegex = try! NSRegularExpression(
        pattern: "\\b\\w+\\s*[\\[({]"
    )

    /// Label-capture patterns for `[]`, `()`, `{}`, `||`.
    private static let labelRegexes: [NSRegularExpression] = [
        "\\[([^\\]]+)\\]",
        "\\(([^)]+)\\)",
        "\\{([^}]+)\\}",
        "\\|([^|]+)\\|",
    ].map { try! NSRegularExpression(pattern: $0) }

    // MARK: - Public API

    /// Validate `source` and return a `ValidationResult` with zero or more issues.
    /// Returns `.valid` immediately for empty/whitespace-only input.
    static func validate(source: String) -> ValidationResult {
        guard !source.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            return .valid
        }

        let lines       = source.components(separatedBy: .newlines)
        let diagramType = DiagramType.detect(from: source)
        var issues: [ValidationIssue] = []

        issues += checkUnknownType(diagramType: diagramType)
        issues += checkUnbalancedDelimiters(lines: lines)
        issues += checkMalformedArrows(lines: lines, diagramType: diagramType)
        issues += checkNodeCount(lines: lines)
        issues += checkLabelLength(lines: lines)
        issues += checkSourceLength(lines: lines)

        // Errors first, then warnings; stable order within each severity tier.
        issues.sort { $0.severity > $1.severity }

        return ValidationResult(issues: issues)
    }

    // MARK: - Rule: unknown type
    //
    // Severity: error
    // Fires when the source is non-empty but the first non-blank line does not
    // match any of the 21 known Mermaid diagram type prefixes.
    // Mirrors: Python validation.py, implicit in DiagramAnalyzer.detect_type()

    static func checkUnknownType(diagramType: DiagramType) -> [ValidationIssue] {
        guard diagramType == .unknown else { return [] }
        return [ValidationIssue(
            severity: .error,
            rule:     .unknownType,
            message:  "Unrecognised diagram type. The first line must declare the type " +
                      "(e.g. \"graph TD\", \"sequenceDiagram\", \"classDiagram\")."
        )]
    }

    // MARK: - Rule: unbalanced delimiters
    //
    // Severity: warning
    // Counts [ ] { } ( ) across all non-comment content.  Reports each unbalanced
    // pair separately so the user knows which delimiter is at fault.
    // Mirrors: Python validation.py, check_unbalanced_brackets()

    static func checkUnbalancedDelimiters(lines: [String]) -> [ValidationIssue] {
        var square = 0, curly = 0, round = 0

        for line in lines {
            for ch in stripComment(line) {
                switch ch {
                case "[": square += 1
                case "]": square -= 1
                case "{": curly  += 1
                case "}": curly  -= 1
                case "(": round  += 1
                case ")": round  -= 1
                default: break
                }
            }
        }

        var issues: [ValidationIssue] = []
        if square != 0 {
            issues.append(ValidationIssue(
                severity: .warning, rule: .unbalancedDelimiter,
                message: "Unbalanced square brackets [ ] (net: \(signed(square)))."
            ))
        }
        if curly != 0 {
            issues.append(ValidationIssue(
                severity: .warning, rule: .unbalancedDelimiter,
                message: "Unbalanced curly braces { } (net: \(signed(curly)))."
            ))
        }
        if round != 0 {
            issues.append(ValidationIssue(
                severity: .warning, rule: .unbalancedDelimiter,
                message: "Unbalanced parentheses ( ) (net: \(signed(round)))."
            ))
        }
        return issues
    }

    // MARK: - Rule: malformed arrows
    //
    // Severity: warning
    // Detects a bare `->` (one dash) that is not part of `-->`, `->>`, or `-->>`.
    // In flowcharts the correct connector is `-->`.  The check is skipped for
    // sequence diagrams where `A->B` is valid Mermaid syntax.
    // Mirrors: Python validation.py, check_malformed_arrows()

    static func checkMalformedArrows(lines: [String], diagramType: DiagramType) -> [ValidationIssue] {
        // Sequence diagrams legitimately use single-dash arrows (A->B, A->>B, A-)B).
        guard diagramType != .sequence else { return [] }

        var issues: [ValidationIssue] = []
        for (idx, line) in lines.enumerated() {
            let content = stripComment(line)
            let range   = NSRange(content.startIndex..., in: content)
            if malformedArrowRegex.firstMatch(in: content, range: range) != nil {
                issues.append(ValidationIssue(
                    severity: .warning,
                    rule:     .malformedArrow,
                    message:  "Possible malformed arrow \"->\" on line \(idx + 1). " +
                              "Use \"-->\" for flowcharts or \"->>\" for sequence diagrams.",
                    line: idx + 1
                ))
            }
        }
        return issues
    }

    // MARK: - Rule: node count > 120
    //
    // Severity: warning (performance advisory)
    // Estimates node count by counting identifier-bracket patterns on non-comment
    // lines: word characters immediately followed by [, (, or {.
    // e.g. nodeA[Label], B(Text), C{Decision} each count as one node.
    // Mirrors: Python validation.py, estimate_node_count()

    static func checkNodeCount(lines: [String]) -> [ValidationIssue] {
        var count = 0
        for line in lines {
            let content = stripComment(line)
            let range   = NSRange(content.startIndex..., in: content)
            count += nodePatternRegex.numberOfMatches(in: content, range: range)
        }

        guard count > 120 else { return [] }
        return [ValidationIssue(
            severity: .warning,
            rule:     .nodeCountExceeded,
            message:  "Estimated node count (\(count)) exceeds 120. Large diagrams may render slowly."
        )]
    }

    // MARK: - Rule: label length > 80 characters
    //
    // Severity: warning (visual overflow advisory)
    // Checks content inside [ ], ( ), { }, and | | for labels that are too long.
    // Reports only the first offending occurrence to keep the banner readable.
    // Mirrors: Python validation.py, check_label_length()

    static func checkLabelLength(lines: [String]) -> [ValidationIssue] {
        for (idx, line) in lines.enumerated() {
            for regex in labelRegexes {
                let range   = NSRange(line.startIndex..., in: line)
                let matches = regex.matches(in: line, range: range)
                for match in matches where match.numberOfRanges > 1 {
                    guard let captureRange = Range(match.range(at: 1), in: line) else { continue }
                    let label = String(line[captureRange])
                    if label.count > 80 {
                        return [ValidationIssue(
                            severity: .warning,
                            rule:     .labelTooLong,
                            message:  "Label on line \(idx + 1) is \(label.count) characters " +
                                      "(limit: 80). Long labels may overflow the diagram.",
                            line: idx + 1
                        )]
                    }
                }
            }
        }
        return []
    }

    // MARK: - Rule: source > 500 lines
    //
    // Severity: warning (performance advisory)
    // Mirrors: Python validation.py, source > 500 lines check

    static func checkSourceLength(lines: [String]) -> [ValidationIssue] {
        guard lines.count > 500 else { return [] }
        return [ValidationIssue(
            severity: .warning,
            rule:     .sourceTooLong,
            message:  "Source has \(lines.count) lines (limit: 500). " +
                      "Very large diagrams may render slowly or fail."
        )]
    }

    // MARK: - Helpers

    /// Strip the Mermaid comment suffix (%% …) from a line to reduce false positives.
    private static func stripComment(_ line: String) -> String {
        guard let range = line.range(of: "%%") else { return line }
        return String(line[line.startIndex ..< range.lowerBound])
    }

    private static func signed(_ n: Int) -> String {
        n >= 0 ? "+\(n)" : "\(n)"
    }
}

// LintIssue.swift
// MermaidPad
//
// Lightweight Mermaid linting value types.

import Foundation

enum LintSeverity: Int, Comparable {
    case warning = 0
    case error = 1

    static func < (lhs: LintSeverity, rhs: LintSeverity) -> Bool {
        lhs.rawValue < rhs.rawValue
    }
}

struct LintIssue: Identifiable, Equatable {
    let id: String
    let severity: LintSeverity
    let message: String
    let line: Int?
}

// ValidationResult.swift
// MermaidPad
//
// Pure value types for diagram validation.
// No SwiftUI imports — usable from unit tests and services without a UI target.

import Foundation

// MARK: - Severity

enum ValidationSeverity: Int, Comparable {
    case warning = 0
    case error   = 1

    static func < (lhs: ValidationSeverity, rhs: ValidationSeverity) -> Bool {
        lhs.rawValue < rhs.rawValue
    }
}

// MARK: - Issue

struct ValidationIssue: Identifiable, Equatable {

    enum Rule: String {
        case unknownType         = "unknown_type"
        case unbalancedDelimiter = "unbalanced_delimiter"
        case malformedArrow      = "malformed_arrow"
        case nodeCountExceeded   = "node_count_exceeded"
        case labelTooLong        = "label_too_long"
        case sourceTooLong       = "source_too_long"
    }

    let id: UUID
    let severity: ValidationSeverity
    let rule: Rule
    let message: String
    let line: Int?  // 1-based; nil when not applicable to a specific line

    init(severity: ValidationSeverity, rule: Rule, message: String, line: Int? = nil) {
        self.id       = UUID()
        self.severity = severity
        self.rule     = rule
        self.message  = message
        self.line     = line
    }

    // UUID is excluded so two issues produced from the same source text compare equal.
    static func == (lhs: ValidationIssue, rhs: ValidationIssue) -> Bool {
        lhs.severity == rhs.severity &&
        lhs.rule     == rhs.rule     &&
        lhs.message  == rhs.message  &&
        lhs.line     == rhs.line
    }
}

// MARK: - Result

struct ValidationResult: Equatable {

    let issues: [ValidationIssue]

    // MARK: Computed helpers

    var isEmpty: Bool { issues.isEmpty }

    var hasErrors: Bool   { issues.contains { $0.severity == .error   } }
    var hasWarnings: Bool { issues.contains { $0.severity == .warning } }

    var highestSeverity: ValidationSeverity? { issues.map(\.severity).max() }

    var errors:   [ValidationIssue] { issues.filter { $0.severity == .error   } }
    var warnings: [ValidationIssue] { issues.filter { $0.severity == .warning } }

    /// The most important issue to surface in the banner: errors before warnings.
    var leadIssue: ValidationIssue? { errors.first ?? warnings.first }

    // MARK: Equatable

    static func == (lhs: ValidationResult, rhs: ValidationResult) -> Bool {
        lhs.issues == rhs.issues
    }

    // MARK: Convenience

    static let valid = ValidationResult(issues: [])
}

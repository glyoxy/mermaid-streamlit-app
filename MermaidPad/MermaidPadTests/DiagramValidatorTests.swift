// DiagramValidatorTests.swift
// MermaidPadTests
//
// Unit tests for DiagramValidator — one or more tests per rule, plus
// integration tests for the public validate() entry point.
//
// Each rule method is internal (no access modifier) so @testable import
// lets tests call them directly for focused, fast coverage.

import XCTest
@testable import MermaidPad

final class DiagramValidatorTests: XCTestCase {

    // MARK: - validate() integration

    func testValidateEmptySourceReturnsValid() {
        XCTAssertEqual(DiagramValidator.validate(source: ""), .valid)
        XCTAssertEqual(DiagramValidator.validate(source: "   \n  \t "), .valid)
    }

    func testValidateCleanFlowchartReturnsValid() {
        let source = "graph TD\n    A[Start] --> B[End]"
        XCTAssertTrue(DiagramValidator.validate(source: source).isEmpty)
    }

    func testValidateErrorsSortBeforeWarnings() {
        // Unknown type (error) combined with an unbalanced delimiter (warning).
        let source = "notADiagram\n    A["
        let result = DiagramValidator.validate(source: source)
        guard result.issues.count >= 2 else {
            XCTFail("Expected at least 2 issues, got \(result.issues.count)")
            return
        }
        XCTAssertEqual(result.issues.first?.severity, .error,
                       "Errors must sort before warnings")
    }

    // MARK: - Rule: unknown type

    func testUnknownTypePassesForFlowchart() {
        XCTAssertTrue(DiagramValidator.checkUnknownType(diagramType: .flowchart).isEmpty)
    }

    func testUnknownTypePassesForSequenceDiagram() {
        XCTAssertTrue(DiagramValidator.checkUnknownType(diagramType: .sequence).isEmpty)
    }

    func testUnknownTypePassesForAllKnownTypes() {
        let knownTypes = DiagramType.allCases.filter { $0 != .unknown }
        for type_ in knownTypes {
            XCTAssertTrue(
                DiagramValidator.checkUnknownType(diagramType: type_).isEmpty,
                "Expected no issues for \(type_.rawValue)"
            )
        }
    }

    func testUnknownTypeErrorForUnknown() {
        let issues = DiagramValidator.checkUnknownType(diagramType: .unknown)
        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.severity, .error)
        XCTAssertEqual(issues.first?.rule, .unknownType)
        XCTAssertTrue(issues.first?.message.contains("Unrecognised") == true)
    }

    // MARK: - Rule: unbalanced delimiters

    func testBalancedDelimitersPass() {
        let lines = ["graph TD", "    A[Start] --> B{End}", "    B --> C(Done)"]
        XCTAssertTrue(DiagramValidator.checkUnbalancedDelimiters(lines: lines).isEmpty)
    }

    func testExtraOpenSquareBracketWarning() {
        let lines = ["graph TD", "    A[Start --> B"]
        let issues = DiagramValidator.checkUnbalancedDelimiters(lines: lines)
        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.rule, .unbalancedDelimiter)
        XCTAssertTrue(issues.first?.message.contains("square brackets") == true)
        XCTAssertTrue(issues.first?.message.contains("+1") == true)
    }

    func testExtraCloseCurlyBraceWarning() {
        let lines = ["graph TD", "    A --> B}"]
        let issues = DiagramValidator.checkUnbalancedDelimiters(lines: lines)
        XCTAssertTrue(issues.contains { $0.message.contains("curly braces") && $0.message.contains("-1") })
    }

    func testExtraOpenParenthesisWarning() {
        let lines = ["graph TD", "    A((Node --> B"]
        let issues = DiagramValidator.checkUnbalancedDelimiters(lines: lines)
        XCTAssertTrue(issues.contains { $0.message.contains("parentheses") })
    }

    func testMultipleUnbalancedPairsEachReported() {
        // One extra [ and one extra { — should produce two separate warnings.
        let lines = ["graph TD", "    A[ --> B{"]
        let issues = DiagramValidator.checkUnbalancedDelimiters(lines: lines)
        XCTAssertGreaterThanOrEqual(issues.count, 2)
        XCTAssertTrue(issues.allSatisfy { $0.severity == .warning })
    }

    func testDelimiterInCommentIsIgnored() {
        // The ] after %% must not be counted; A[Node] is balanced.
        let lines = ["graph TD", "    A[Node] %% this ] bracket is a comment"]
        XCTAssertTrue(DiagramValidator.checkUnbalancedDelimiters(lines: lines).isEmpty)
    }

    // MARK: - Rule: malformed arrows

    func testDoubleDashArrowPasses() {
        let lines = ["graph TD", "    A --> B"]
        XCTAssertTrue(
            DiagramValidator.checkMalformedArrows(lines: lines, diagramType: .flowchart).isEmpty
        )
    }

    func testDoubleArrowheadPasses() {
        // A ->> B should not be flagged (lookahead blocks -> followed by >).
        let lines = ["graph TD", "    A ->> B"]
        XCTAssertTrue(
            DiagramValidator.checkMalformedArrows(lines: lines, diagramType: .flowchart).isEmpty
        )
    }

    func testSingleDashArrowWarningInFlowchart() {
        let lines = ["graph TD", "    A -> B"]
        let issues = DiagramValidator.checkMalformedArrows(lines: lines, diagramType: .flowchart)
        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.rule, .malformedArrow)
        XCTAssertEqual(issues.first?.line, 2)
        XCTAssertTrue(issues.first?.message.contains("-->") == true)
    }

    func testSingleDashArrowSkippedInSequenceDiagram() {
        // `A->B` is valid Mermaid sequence syntax — rule must not fire.
        let lines = ["sequenceDiagram", "    A->B: message"]
        XCTAssertTrue(
            DiagramValidator.checkMalformedArrows(lines: lines, diagramType: .sequence).isEmpty
        )
    }

    func testArrowInCommentIgnored() {
        // The `->` lives after `%%` and must not trigger the rule.
        let lines = ["graph TD", "    A --> B %% A -> B is old syntax"]
        XCTAssertTrue(
            DiagramValidator.checkMalformedArrows(lines: lines, diagramType: .flowchart).isEmpty
        )
    }

    // MARK: - Rule: node count

    func testNodeCountBelowThresholdPasses() {
        let lines = ["graph TD",
                     "    A[a] --> B[b]",
                     "    B --> C[c]"]
        XCTAssertTrue(DiagramValidator.checkNodeCount(lines: lines).isEmpty)
    }

    func testNodeCountExactly120Passes() {
        // Pattern "N\(n)[node]" contributes exactly one match to the regex per node.
        let nodes = (1...120).map { "    N\($0)[node\($0)]" }
        let lines = ["graph TD"] + nodes
        XCTAssertTrue(DiagramValidator.checkNodeCount(lines: lines).isEmpty,
                      "Exactly 120 nodes should not trigger the warning")
    }

    func testNodeCountOf121Warns() {
        let nodes = (1...121).map { "    N\($0)[node\($0)]" }
        let lines = ["graph TD"] + nodes
        let issues = DiagramValidator.checkNodeCount(lines: lines)
        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.rule, .nodeCountExceeded)
        XCTAssertTrue(issues.first?.message.contains("121") == true)
    }

    // MARK: - Rule: label length

    func testShortLabelPasses() {
        let lines = ["graph TD", "    A[Short label]"]
        XCTAssertTrue(DiagramValidator.checkLabelLength(lines: lines).isEmpty)
    }

    func testLabelExactly80CharsPasses() {
        let label = String(repeating: "x", count: 80)
        let lines = ["graph TD", "    A[\(label)]"]
        XCTAssertTrue(DiagramValidator.checkLabelLength(lines: lines).isEmpty,
                      "Exactly 80 characters should not trigger the warning")
    }

    func testLabelOf81CharsInSquareBracketsWarns() {
        let label = String(repeating: "x", count: 81)
        let lines = ["graph TD", "    A[\(label)]"]
        let issues = DiagramValidator.checkLabelLength(lines: lines)
        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.rule, .labelTooLong)
        XCTAssertEqual(issues.first?.line, 2)
        XCTAssertTrue(issues.first?.message.contains("81") == true)
    }

    func testLongLabelInParenthesisWarns() {
        let label = String(repeating: "y", count: 85)
        let lines = ["graph TD", "    A(\(label))"]
        XCTAssertEqual(DiagramValidator.checkLabelLength(lines: lines).first?.rule, .labelTooLong)
    }

    func testLongLabelInPipesWarns() {
        let label = String(repeating: "z", count: 82)
        let lines = ["graph TD", "    A -->|\(label)| B"]
        XCTAssertEqual(DiagramValidator.checkLabelLength(lines: lines).first?.rule, .labelTooLong)
    }

    func testLongLabelReportsFirstOccurrenceLineNumber() {
        let short = String(repeating: "a", count: 10)
        let long  = String(repeating: "b", count: 90)
        // Line 3 has the long label; line 2 has a short one.
        let lines = ["graph TD",
                     "    A[\(short)]",
                     "    B[\(long)]"]
        let issues = DiagramValidator.checkLabelLength(lines: lines)
        XCTAssertEqual(issues.first?.line, 3)
    }

    // MARK: - Rule: source length

    func testSourceExactly500LinesPasses() {
        let lines = Array(repeating: "    A --> B", count: 500)
        XCTAssertTrue(DiagramValidator.checkSourceLength(lines: lines).isEmpty,
                      "Exactly 500 lines should not trigger the warning")
    }

    func testSourceOf501LinesWarns() {
        let lines = Array(repeating: "    A --> B", count: 501)
        let issues = DiagramValidator.checkSourceLength(lines: lines)
        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.rule, .sourceTooLong)
        XCTAssertTrue(issues.first?.message.contains("501") == true)
    }

    // MARK: - ValidationResult helpers

    func testValidResultIsEmpty() {
        XCTAssertTrue(ValidationResult.valid.isEmpty)
        XCTAssertFalse(ValidationResult.valid.hasErrors)
        XCTAssertFalse(ValidationResult.valid.hasWarnings)
        XCTAssertNil(ValidationResult.valid.leadIssue)
        XCTAssertNil(ValidationResult.valid.highestSeverity)
    }

    func testLeadIssueReturnsErrorBeforeWarning() {
        let warning = ValidationIssue(severity: .warning, rule: .malformedArrow,   message: "warn")
        let error   = ValidationIssue(severity: .error,   rule: .unknownType,      message: "err")
        let result  = ValidationResult(issues: [warning, error])
        XCTAssertEqual(result.leadIssue?.severity, .error)
        XCTAssertEqual(result.leadIssue?.rule, .unknownType)
    }

    func testHighestSeverityWithOnlyWarning() {
        let warning = ValidationIssue(severity: .warning, rule: .sourceTooLong, message: "w")
        let result  = ValidationResult(issues: [warning])
        XCTAssertEqual(result.highestSeverity, .warning)
        XCTAssertFalse(result.hasErrors)
        XCTAssertTrue(result.hasWarnings)
    }

    func testValidationIssueEqualityExcludesID() {
        // Two issues built from identical parameters (different UUIDs) must compare equal.
        let a = ValidationIssue(severity: .error, rule: .unknownType, message: "x", line: 1)
        let b = ValidationIssue(severity: .error, rule: .unknownType, message: "x", line: 1)
        XCTAssertNotEqual(a.id, b.id, "UUIDs should differ")
        XCTAssertEqual(a, b, "Issues with same content should be equal despite different IDs")
    }
}

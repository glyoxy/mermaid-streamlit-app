// LintingServiceTests.swift
// MermaidPadTests

import XCTest
@testable import MermaidPad

final class LintingServiceTests: XCTestCase {

    func testValidFlowchartHasNoLintIssues() {
        let issues = LintingService.lint(source: """
        graph TD
            A[Start] --> B[Finish]
        """)

        XCTAssertTrue(issues.isEmpty)
    }

    func testEmptyDocumentReturnsError() {
        let issues = LintingService.lint(source: " \n  ")

        XCTAssertEqual(issues.count, 1)
        XCTAssertEqual(issues.first?.severity, .error)
        XCTAssertTrue(issues.first?.message.contains("empty") == true)
    }

    func testMissingDiagramTypeReturnsError() {
        let issues = LintingService.lint(source: "A --> B")

        XCTAssertTrue(issues.contains {
            $0.severity == .error && $0.message.contains("Missing diagram type")
        })
    }

    func testUnsupportedDiagramKeywordReturnsError() {
        let issues = LintingService.lint(source: """
        fooDiagram
            A --> B
        """)

        XCTAssertTrue(issues.contains {
            $0.severity == .error && $0.message.contains("Unsupported")
        })
    }

    func testOrphanArrowReturnsLineIssue() {
        let issues = LintingService.lint(source: """
        graph TD
            A[Start]
            --> B[Finish]
        """)

        XCTAssertTrue(issues.contains {
            $0.severity == .error &&
            $0.message.contains("missing a source or destination") &&
            $0.line == 3
        })
    }

    func testDuplicateNodeIDsReturnWarning() {
        let issues = LintingService.lint(source: """
        graph TD
            A[Start]
            A[Duplicate]
            A --> B[Finish]
        """)

        XCTAssertTrue(issues.contains {
            $0.severity == .warning &&
            $0.message.contains("Node ID \"A\"") &&
            $0.line == 3
        })
    }
}

// DiagramTypeTests.swift
// MermaidPadTests
//
// Unit tests for DiagramType.detect(from:).
// Each test verifies one canonical first-line prefix and the resulting enum case.
// Edge cases cover whitespace, mixed case, and empty input.

import XCTest
@testable import MermaidPad

final class DiagramTypeTests: XCTestCase {

    // MARK: - Canonical type detection

    func testFlowchartGraphTD() {
        XCTAssertEqual(DiagramType.detect(from: "graph TD\n    A --> B"), .flowchart)
    }

    func testFlowchartGraphLR() {
        XCTAssertEqual(DiagramType.detect(from: "graph LR\n    A --> B"), .flowchart)
    }

    func testFlowchartKeyword() {
        XCTAssertEqual(DiagramType.detect(from: "flowchart LR\n    A --> B"), .flowchart)
    }

    func testSequenceDiagram() {
        XCTAssertEqual(DiagramType.detect(from: "sequenceDiagram\n    Alice ->> Bob: Hello"), .sequence)
    }

    func testClassDiagram() {
        XCTAssertEqual(DiagramType.detect(from: "classDiagram\n    Animal <|-- Duck"), .classDiagram)
    }

    func testStateDiagram() {
        XCTAssertEqual(DiagramType.detect(from: "stateDiagram-v2\n    [*] --> Still"), .stateDiagram)
    }

    func testErDiagram() {
        XCTAssertEqual(DiagramType.detect(from: "erDiagram\n    CUSTOMER ||--o{ ORDER : places"), .er)
    }

    func testGantt() {
        XCTAssertEqual(DiagramType.detect(from: "gantt\n    title A Gantt Diagram"), .gantt)
    }

    func testPie() {
        XCTAssertEqual(DiagramType.detect(from: "pie title Pets adopted\n    \"Dogs\" : 386"), .pie)
    }

    func testJourney() {
        XCTAssertEqual(DiagramType.detect(from: "journey\n    title My working day"), .journey)
    }

    func testTimeline() {
        XCTAssertEqual(DiagramType.detect(from: "timeline\n    title History of Social Media"), .timeline)
    }

    func testMindmap() {
        XCTAssertEqual(DiagramType.detect(from: "mindmap\n    root((mindmap))"), .mindmap)
    }

    func testQuadrantChart() {
        XCTAssertEqual(DiagramType.detect(from: "quadrantChart\n    title Reach and engagement"), .quadrant)
    }

    func testSankeyBeta() {
        XCTAssertEqual(DiagramType.detect(from: "sankey-beta\n    A,B,100"), .sankey)
    }

    func testRequirementDiagram() {
        XCTAssertEqual(DiagramType.detect(from: "requirementDiagram\n    requirement test_req {"), .requirement)
    }

    func testC4Context() {
        XCTAssertEqual(DiagramType.detect(from: "C4Context\n    title System Context"), .c4)
    }

    func testKanban() {
        XCTAssertEqual(DiagramType.detect(from: "kanban\n    todo"), .kanban)
    }

    func testPacketBeta() {
        XCTAssertEqual(DiagramType.detect(from: "packet-beta\n    0-15: Source Port"), .packet)
    }

    func testGitgraph() {
        XCTAssertEqual(DiagramType.detect(from: "gitGraph\n    commit"), .gitgraph)
    }

    func testBlockBeta() {
        XCTAssertEqual(DiagramType.detect(from: "block-beta\n    columns 3"), .block)
    }

    func testArchitectureBeta() {
        XCTAssertEqual(DiagramType.detect(from: "architecture-beta\n    service db"), .architecture)
    }

    func testRadarBeta() {
        XCTAssertEqual(DiagramType.detect(from: "radar-beta\n    axis"), .radar)
    }

    func testXyChartBeta() {
        XCTAssertEqual(DiagramType.detect(from: "xychart-beta\n    title Sales"), .xychart)
    }

    // MARK: - Edge cases

    func testEmptyStringReturnsUnknown() {
        XCTAssertEqual(DiagramType.detect(from: ""), .unknown)
    }

    func testWhitespaceOnlyReturnsUnknown() {
        XCTAssertEqual(DiagramType.detect(from: "   \n\n  "), .unknown)
    }

    func testArbitraryTextReturnsUnknown() {
        XCTAssertEqual(DiagramType.detect(from: "Hello, world!"), .unknown)
    }

    func testLeadingBlankLineIsSkipped() {
        let source = "\n\nsequenceDiagram\n    Alice ->> Bob: Hi"
        XCTAssertEqual(DiagramType.detect(from: source), .sequence)
    }

    func testCaseInsensitiveDetection() {
        // "GRAPH TD" should still match flowchart
        XCTAssertEqual(DiagramType.detect(from: "GRAPH TD\n    A --> B"), .flowchart)
    }

    func testLeadingWhitespaceStripped() {
        XCTAssertEqual(DiagramType.detect(from: "  graph TD\n    A --> B"), .flowchart)
    }

    // MARK: - Enum integrity

    func testAllCasesCount() {
        // Must stay in sync with Python MermaidType enum (22 cases).
        XCTAssertEqual(DiagramType.allCases.count, 22)
    }

    func testAllCasesHaveNonEmptyDisplayName() {
        for type_ in DiagramType.allCases {
            XCTAssertFalse(type_.displayName.isEmpty, "\(type_.rawValue) has empty displayName")
        }
    }

    func testAllCasesHaveNonEmptySystemImage() {
        for type_ in DiagramType.allCases {
            XCTAssertFalse(type_.systemImage.isEmpty, "\(type_.rawValue) has empty systemImage")
        }
    }
}

// DiagramMetadataTests.swift
// MermaidPadTests

import XCTest
@testable import MermaidPad

final class DiagramMetadataTests: XCTestCase {

    func testMetadataCanBeCreated() {
        let created = Date(timeIntervalSince1970: 1_700_000_000)
        let updated = Date(timeIntervalSince1970: 1_700_000_100)
        let metadata = DiagramMetadata(
            title: "System Flow",
            description: "Main request path",
            tags: ["architecture", "api"],
            diagramType: .flowchart,
            author: "MermaidPad",
            createdAt: created,
            updatedAt: updated
        )

        XCTAssertEqual(metadata.title, "System Flow")
        XCTAssertEqual(metadata.description, "Main request path")
        XCTAssertEqual(metadata.tags, ["architecture", "api"])
        XCTAssertEqual(metadata.diagramType, .flowchart)
        XCTAssertEqual(metadata.author, "MermaidPad")
        XCTAssertEqual(metadata.createdAt, created)
        XCTAssertEqual(metadata.updatedAt, updated)
    }

    func testTagTextRoundTripTrimsEmptyValues() {
        var metadata = DiagramMetadata()
        metadata.tagText = " governance,  implementation ,, release "

        XCTAssertEqual(metadata.tags, ["governance", "implementation", "release"])
        XCTAssertEqual(metadata.tagText, "governance, implementation, release")
    }
}

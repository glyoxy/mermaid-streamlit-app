// EnvironmentStatusTests.swift
// MermaidPadTests

import XCTest
@testable import MermaidPad

final class EnvironmentStatusTests: XCTestCase {

    func testReadySummaryNamesMmdcPath() {
        let status = EnvironmentStatus(
            nodePath: "/opt/homebrew/bin/node",
            nodeVersion: "v20.0.0",
            npxPath: "/opt/homebrew/bin/npx",
            mmdcPath: "/opt/homebrew/bin/mmdc",
            readiness: .ready,
            checks: []
        )

        XCTAssertTrue(status.isUsable)
        XCTAssertTrue(status.summary.contains("Ready"))
        XCTAssertTrue(status.summary.contains("/opt/homebrew/bin/mmdc"))
    }

    func testBlockedSummaryExplainsMissingRuntime() {
        let status = EnvironmentStatus(
            nodePath: nil,
            nodeVersion: nil,
            npxPath: nil,
            mmdcPath: nil,
            readiness: .blocked,
            checks: []
        )

        XCTAssertFalse(status.isUsable)
        XCTAssertTrue(status.summary.contains("Blocked"))
        XCTAssertTrue(status.summary.contains("Node.js"))
        XCTAssertTrue(status.summary.contains("npx"))
    }
}

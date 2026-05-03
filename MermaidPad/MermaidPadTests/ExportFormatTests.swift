// ExportFormatTests.swift
// MermaidPadTests

import XCTest
@testable import MermaidPad

final class ExportFormatTests: XCTestCase {

    func testAllExpectedFormatsAreAvailable() {
        XCTAssertEqual(ExportFormat.allCases, [.svg, .png, .pdf])
    }

    func testFormatsHaveDisplayNamesAndExtensions() {
        for format in ExportFormat.allCases {
            XCTAssertFalse(format.displayName.isEmpty)
            XCTAssertFalse(format.fileExtension.isEmpty)
            XCTAssertEqual(format.fileExtension, format.rawValue)
        }
    }
}

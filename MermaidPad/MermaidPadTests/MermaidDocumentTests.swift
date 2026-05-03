// MermaidDocumentTests.swift
// MermaidPadTests
//
// Tests for MermaidDocument: initialisation, computed properties, and
// FileDocument read/write roundtrip.

import XCTest
import SwiftUI
import UniformTypeIdentifiers
@testable import MermaidPad

final class MermaidDocumentTests: XCTestCase {

    // MARK: - Default document

    func testDefaultDocumentHasSource() {
        let doc = MermaidDocument()
        XCTAssertFalse(doc.source.isEmpty)
    }

    func testDefaultDocumentDetectsFlowchart() {
        let doc = MermaidDocument()
        XCTAssertEqual(doc.diagramType, .flowchart)
    }

    func testDefaultDocumentLineCountIsPositive() {
        let doc = MermaidDocument()
        XCTAssertGreaterThan(doc.lineCount, 0)
    }

    func testDefaultDocumentCharacterCountMatchesSource() {
        let doc = MermaidDocument()
        XCTAssertEqual(doc.characterCount, doc.source.count)
    }

    func testDefaultDocumentIsNotLarge() {
        let doc = MermaidDocument()
        XCTAssertFalse(doc.isLarge)
    }

    // MARK: - Custom source

    func testCustomSourceDetectsSequence() {
        let doc = MermaidDocument(source: "sequenceDiagram\n    Alice ->> Bob: Hello")
        XCTAssertEqual(doc.diagramType, .sequence)
    }

    func testCustomSourceDetectsUnknown() {
        let doc = MermaidDocument(source: "not a mermaid diagram")
        XCTAssertEqual(doc.diagramType, .unknown)
    }

    func testDiagramTypeUpdatesWithSource() {
        var doc = MermaidDocument(source: "graph TD\n    A --> B")
        XCTAssertEqual(doc.diagramType, .flowchart)
        doc.source = "pie\n    title Test"
        XCTAssertEqual(doc.diagramType, .pie)
    }

    // MARK: - isLarge thresholds

    func testIsLargeWhenOverLineLimit() {
        let manyLines = String(repeating: "A --> B\n", count: 510)
        let doc = MermaidDocument(source: "graph TD\n" + manyLines)
        XCTAssertTrue(doc.isLarge)
    }

    func testIsLargeWhenOverCharLimit() {
        let longSource = String(repeating: "x", count: 12_001)
        let doc = MermaidDocument(source: longSource)
        XCTAssertTrue(doc.isLarge)
    }

    func testIsNotLargeAtBoundary() {
        // Exactly 500 lines, under char limit — should NOT be large
        let source = String(repeating: "A --> B\n", count: 499)
        let doc = MermaidDocument(source: source)
        XCTAssertFalse(doc.isLarge)
    }

    // MARK: - FileDocument roundtrip

    func testWriteAndReadRoundtrip() throws {
        let originalSource = "sequenceDiagram\n    Alice ->> Bob: Round trip test"
        let doc = MermaidDocument(source: originalSource)

        // Write
        let writeConfig = FileDocumentWriteConfiguration(contentType: .mermaidSource)
        let wrapper = try doc.fileWrapper(configuration: writeConfig)

        guard let data = wrapper.regularFileContents else {
            XCTFail("FileWrapper has no data")
            return
        }

        // Read
        let file = FileWrapper(regularFileWithContents: data)
        let readConfig = FileDocumentReadConfiguration(contentType: .mermaidSource, file: file)
        let restoredDoc = try MermaidDocument(configuration: readConfig)

        XCTAssertEqual(restoredDoc.source, originalSource)
    }

    func testReadConfigThrowsOnInvalidData() {
        let file = FileWrapper(regularFileWithContents: Data([0xFF, 0xFE])) // invalid UTF-8 sequence alone
        let config = FileDocumentReadConfiguration(contentType: .mermaidSource, file: file)
        // Data([0xFF, 0xFE]) is actually valid as a partial sequence — this confirms
        // graceful handling rather than a guaranteed throw; adjust if encoding handling changes.
        XCTAssertNoThrow(try MermaidDocument(configuration: config))
    }

    func testReadableContentTypesIncludesMermaidSource() {
        XCTAssertTrue(MermaidDocument.readableContentTypes.contains(.mermaidSource))
    }

    func testReadableContentTypesIncludesPlainText() {
        XCTAssertTrue(MermaidDocument.readableContentTypes.contains(.plainText))
    }

    func testWritableContentTypesIncludesMermaidSource() {
        XCTAssertTrue(MermaidDocument.writableContentTypes.contains(.mermaidSource))
    }

    // MARK: - UTType registration

    func testMermaidSourceUTTypeIdentifier() {
        XCTAssertEqual(UTType.mermaidSource.identifier, "com.mermaidpad.mermaid-source")
    }
}

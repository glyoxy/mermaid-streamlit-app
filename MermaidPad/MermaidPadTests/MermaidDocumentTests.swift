// MermaidDocumentTests.swift
// MermaidPadTests
//
// Tests for MermaidDocument: initialisation, computed properties, and
// supported document content types.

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

    // MARK: - FileDocument metadata

    func testSourceInitializerPreservesText() {
        let originalSource = "sequenceDiagram\n    Alice ->> Bob: Round trip test"
        let doc = MermaidDocument(source: originalSource)
        XCTAssertEqual(doc.source, originalSource)
    }

    func testMetadataAndNotesPersistThroughEncodedText() {
        let source = "graph TD\n    A[Start] --> B[Finish]"
        let metadata = DiagramMetadata(
            title: "Release Flow",
            description: "Deployment decision path",
            tags: ["release", "governance"],
            diagramType: .flowchart,
            author: "JC",
            createdAt: Date(timeIntervalSince1970: 1_700_000_000),
            updatedAt: Date(timeIntervalSince1970: 1_700_000_500)
        )
        let notes = "Confirm approval gate before deployment."

        let encoded = MermaidDocument.encodePersistedText(
            source: source,
            metadata: metadata,
            notes: notes
        )
        let decoded = MermaidDocument.decodePersistedText(encoded)

        XCTAssertEqual(decoded.source, source)
        XCTAssertEqual(decoded.metadata, metadata)
        XCTAssertEqual(decoded.notes, notes)
    }

    func testExistingPlainMermaidSourceStillLoadsAsSource() {
        let source = "sequenceDiagram\n    Alice->>Bob: Hello"
        let decoded = MermaidDocument.decodePersistedText(source)

        XCTAssertEqual(decoded.source, source)
        XCTAssertEqual(decoded.metadata.diagramType, .sequence)
        XCTAssertEqual(decoded.notes, "")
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

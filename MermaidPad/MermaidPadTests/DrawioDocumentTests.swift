// DrawioDocumentTests.swift
// MermaidPadTests
//
// Unit tests for DrawioDocument: initialisation, XML persistence,
// isValidXML heuristic, and UTType registration.

import XCTest
import SwiftUI
import UniformTypeIdentifiers
@testable import MermaidPad

final class DrawioDocumentTests: XCTestCase {

    // MARK: - Default initialisation

    func testDefaultXMLIsNotEmpty() {
        let doc = DrawioDocument()
        XCTAssertFalse(doc.xmlContent.isEmpty,
                       "Default XML must not be empty")
    }

    func testDefaultXMLContainsMxGraphModel() {
        let doc = DrawioDocument()
        XCTAssertTrue(doc.xmlContent.contains("<mxGraphModel"),
                      "Default XML must contain <mxGraphModel>")
    }

    func testDefaultXMLContainsTwoDefaultCells() {
        let xml = DrawioDocument.defaultXML
        XCTAssertTrue(xml.contains("id=\"0\""), "Default XML must include cell id=0")
        XCTAssertTrue(xml.contains("id=\"1\""), "Default XML must include cell id=1")
    }

    func testCustomXMLInitialiser() {
        let customXML = "<mxGraphModel><root><mxCell id=\"0\"/></root></mxGraphModel>"
        let doc = DrawioDocument(xmlContent: customXML)
        XCTAssertEqual(doc.xmlContent, customXML)
    }

    // MARK: - isValidXML

    func testIsValidXMLForDefaultContent() {
        XCTAssertTrue(DrawioDocument().isValidXML)
    }

    func testIsValidXMLRecognisesMxGraphModel() {
        let doc = DrawioDocument(xmlContent: "<mxGraphModel/>")
        XCTAssertTrue(doc.isValidXML)
    }

    func testIsValidXMLRecognisesMxfile() {
        let doc = DrawioDocument(xmlContent: "<mxfile host=\"app.diagrams.net\"><diagram></diagram></mxfile>")
        XCTAssertTrue(doc.isValidXML)
    }

    func testIsValidXMLReturnsFalseForEmptyString() {
        let doc = DrawioDocument(xmlContent: "")
        XCTAssertFalse(doc.isValidXML)
    }

    func testIsValidXMLReturnsFalseForPlainText() {
        let doc = DrawioDocument(xmlContent: "Hello, world!")
        XCTAssertFalse(doc.isValidXML)
    }

    func testIsValidXMLReturnsFalseForArbitraryXML() {
        let doc = DrawioDocument(xmlContent: "<html><body>Not a diagram</body></html>")
        XCTAssertFalse(doc.isValidXML)
    }

    func testIsValidXMLIgnoresLeadingWhitespace() {
        let doc = DrawioDocument(xmlContent: "   \n\t<mxGraphModel/>")
        XCTAssertTrue(doc.isValidXML)
    }

    // MARK: - Serialisation
    //
    // FileDocumentReadConfiguration / WriteConfiguration have no public
    // initialisers (they are created by the framework), so we test the
    // underlying UTF-8 serialisation directly.

    func testXMLRoundTripsViaUTF8() throws {
        let original = "<mxGraphModel><root><mxCell id=\"0\"/></root></mxGraphModel>"
        let data = try XCTUnwrap(original.data(using: .utf8))
        let decoded = try XCTUnwrap(String(data: data, encoding: .utf8))
        XCTAssertEqual(decoded, original)
    }

    func testUnicodeXMLRoundTripsViaUTF8() throws {
        let xml = "<mxGraphModel><!-- résumé --></mxGraphModel>"
        let data = try XCTUnwrap(xml.data(using: .utf8))
        let decoded = try XCTUnwrap(String(data: data, encoding: .utf8))
        XCTAssertEqual(decoded, xml)
    }

    func testNonUTF8DataProducesNilString() {
        // Lone high-byte: not valid UTF-8.
        let badData = Data([0xFF, 0xFE, 0x00])
        XCTAssertNil(String(data: badData, encoding: .utf8),
                     "Non-UTF-8 data must fail to decode as UTF-8")
    }

    // MARK: - UTType

    func testDrawioFormatIdentifier() {
        XCTAssertEqual(UTType.drawioFormat.identifier, "com.mermaidpad.drawio-diagram")
    }

    func testDrawioFormatConformsToXML() {
        XCTAssertTrue(UTType.drawioFormat.conforms(to: .xml),
                      "drawioFormat must conform to public.xml")
    }

    func testReadableContentTypesContainsDrawioFormat() {
        XCTAssertTrue(DrawioDocument.readableContentTypes.contains(.drawioFormat))
    }

    func testWritableContentTypesContainsDrawioFormat() {
        XCTAssertTrue(DrawioDocument.writableContentTypes.contains(.drawioFormat))
    }

    // MARK: - Mutation

    func testXMLContentIsMutable() {
        var doc = DrawioDocument()
        let newXML = "<mxGraphModel><root/></mxGraphModel>"
        doc.xmlContent = newXML
        XCTAssertEqual(doc.xmlContent, newXML)
    }

    func testMutatingXMLUpdatesIsValidXML() {
        var doc = DrawioDocument(xmlContent: "garbage")
        XCTAssertFalse(doc.isValidXML)
        doc.xmlContent = "<mxGraphModel/>"
        XCTAssertTrue(doc.isValidXML)
    }
}

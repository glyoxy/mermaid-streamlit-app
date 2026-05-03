// TemplateServiceTests.swift
// MermaidPadTests

import XCTest
@testable import MermaidPad

final class TemplateServiceTests: XCTestCase {

    func testBuiltInTemplatesAreReturned() {
        XCTAssertFalse(TemplateService.builtInTemplates().isEmpty)
    }

    func testTemplatesHaveRequiredFields() {
        for template in TemplateService.builtInTemplates() {
            XCTAssertFalse(template.id.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            XCTAssertFalse(template.name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            XCTAssertNotEqual(template.diagramType, .unknown)
            XCTAssertFalse(template.description.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            XCTAssertFalse(template.mermaidSource.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        }
    }

    func testKeyTemplateTypesArePresent() {
        let types = Set(TemplateService.builtInTemplates().map(\.diagramType))
        XCTAssertTrue(types.contains(.flowchart))
        XCTAssertTrue(types.contains(.sequence))
        XCTAssertTrue(types.contains(.classDiagram))
        XCTAssertTrue(types.contains(.er))
        XCTAssertTrue(types.contains(.stateDiagram))
        XCTAssertTrue(types.contains(.gantt))
        XCTAssertTrue(types.contains(.timeline))
        XCTAssertTrue(types.contains(.journey))
        XCTAssertTrue(types.contains(.mindmap))
    }

    func testTemplateSourcesMatchDeclaredTypes() {
        for template in TemplateService.builtInTemplates() {
            XCTAssertEqual(
                DiagramType.detect(from: template.mermaidSource),
                template.diagramType,
                "\(template.name) source should detect as \(template.diagramType.displayName)"
            )
        }
    }
}

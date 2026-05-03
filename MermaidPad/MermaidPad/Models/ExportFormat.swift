// ExportFormat.swift
// MermaidPad
//
// File formats supported by the Mermaid CLI export workflow.

import Foundation
import UniformTypeIdentifiers

enum ExportFormat: String, CaseIterable, Identifiable {
    case svg
    case png
    case pdf

    var id: String { rawValue }

    var displayName: String {
        switch self {
        case .svg: return "SVG"
        case .png: return "PNG"
        case .pdf: return "PDF"
        }
    }

    var fileExtension: String { rawValue }

    var rendererName: String {
        displayName.lowercased()
    }

    var contentType: UTType {
        switch self {
        case .svg:
            return UTType(filenameExtension: "svg") ?? .xml
        case .png:
            return .png
        case .pdf:
            return .pdf
        }
    }
}

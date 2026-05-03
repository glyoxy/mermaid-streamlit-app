// SidebarView.swift
// MermaidPad
//
// Slice 1: minimal sidebar showing the detected diagram type.
// Full document outline / project navigator planned for Slice 4.

import SwiftUI

struct SidebarView: View {

    @Binding var document: MermaidDocument

    var body: some View {
        List {
            Section("Document") {
                Label {
                    Text(document.diagramType.displayName)
                        .font(.subheadline)
                } icon: {
                    Image(systemName: document.diagramType.systemImage)
                        .foregroundStyle(Color.accentColor)
                }

                Label {
                    Text("\(document.lineCount) lines")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                } icon: {
                    Image(systemName: "text.alignleft")
                        .foregroundStyle(.secondary)
                }

                Label {
                    Text("\(document.characterCount) chars")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                } icon: {
                    Image(systemName: "character.cursor.ibeam")
                        .foregroundStyle(.secondary)
                }

                if document.isLarge {
                    Label {
                        Text("Large diagram")
                            .font(.subheadline)
                            .foregroundStyle(.orange)
                    } icon: {
                        Image(systemName: "exclamationmark.triangle")
                            .foregroundStyle(.orange)
                    }
                }
            }

            Section("Rendering") {
                Label("Live preview active", systemImage: "checkmark.circle.fill")
                    .font(.subheadline)
                    .foregroundStyle(.green)
                Label("SVG via mmdc / npx", systemImage: "arrow.triangle.2.circlepath")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
            }
        }
        .listStyle(.sidebar)
        .navigationTitle("MermaidPad")
    }
}

#Preview {
    SidebarView(document: .constant(MermaidDocument()))
        .frame(width: 200, height: 400)
}

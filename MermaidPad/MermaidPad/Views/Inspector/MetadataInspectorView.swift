// MetadataInspectorView.swift
// MermaidPad
//
// Collapsible metadata and notes inspector for the current document.

import SwiftUI

struct MetadataInspectorView: View {

    @Binding var document: MermaidDocument
    @State private var metadataExpanded = true
    @State private var notesExpanded = true

    private let timestampFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        formatter.timeStyle = .short
        return formatter
    }()

    var body: some View {
        ScrollView {
            VStack(spacing: 0) {
                disclosureHeader("Metadata", isExpanded: $metadataExpanded, systemImage: "info.circle")
                if metadataExpanded {
                    metadataFields
                        .padding(12)
                }

                Divider()

                disclosureHeader("Notes", isExpanded: $notesExpanded, systemImage: "note.text")
                if notesExpanded {
                    notesEditor
                        .padding(12)
                }
            }
        }
        .background(Color(.textBackgroundColor))
        .navigationTitle("Inspector")
    }

    private var metadataFields: some View {
        VStack(alignment: .leading, spacing: 12) {
            field("Title") {
                TextField("Untitled", text: binding(\.title))
            }

            field("Description") {
                TextField("Description", text: binding(\.description), axis: .vertical)
                    .lineLimit(2...4)
            }

            field("Tags") {
                TextField("tag, another tag", text: tagBinding)
            }

            field("Author") {
                TextField("Author", text: binding(\.author))
            }

            readOnlyRow("Type", document.diagramType.displayName)
            readOnlyRow("Created", timestampFormatter.string(from: document.metadata.createdAt))
            readOnlyRow("Updated", timestampFormatter.string(from: document.metadata.updatedAt))
        }
    }

    private var notesEditor: some View {
        TextEditor(text: notesBinding)
            .font(.system(.body))
            .scrollContentBackground(.hidden)
            .background(Color(.controlBackgroundColor), in: RoundedRectangle(cornerRadius: 8))
            .frame(minHeight: 160)
    }

    private func disclosureHeader(
        _ title: String,
        isExpanded: Binding<Bool>,
        systemImage: String
    ) -> some View {
        Button {
            isExpanded.wrappedValue.toggle()
        } label: {
            HStack(spacing: 8) {
                Image(systemName: isExpanded.wrappedValue ? "chevron.down" : "chevron.right")
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(.secondary)
                    .frame(width: 12)

                Label(title, systemImage: systemImage)
                    .font(.subheadline.weight(.semibold))

                Spacer()
            }
            .contentShape(Rectangle())
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
        }
        .buttonStyle(.plain)
        .background(.bar)
    }

    private func field<Content: View>(_ title: String, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(title)
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)
            content()
                .textFieldStyle(.roundedBorder)
        }
    }

    private func readOnlyRow(_ title: String, _ value: String) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(title)
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)
            Text(value)
                .font(.subheadline)
                .foregroundStyle(.primary)
                .textSelection(.enabled)
                .frame(maxWidth: .infinity, alignment: .leading)
        }
    }

    private func binding(_ keyPath: WritableKeyPath<DiagramMetadata, String>) -> Binding<String> {
        Binding(
            get: { document.metadata[keyPath: keyPath] },
            set: { value in
                document.metadata[keyPath: keyPath] = value
                document.markUpdated()
            }
        )
    }

    private var tagBinding: Binding<String> {
        Binding(
            get: { document.metadata.tagText },
            set: { value in
                document.metadata.tagText = value
                document.markUpdated()
            }
        )
    }

    private var notesBinding: Binding<String> {
        Binding(
            get: { document.notes },
            set: { value in
                document.notes = value
                document.markUpdated()
            }
        )
    }
}

#Preview {
    MetadataInspectorView(document: .constant(MermaidDocument()))
        .frame(width: 300, height: 560)
}

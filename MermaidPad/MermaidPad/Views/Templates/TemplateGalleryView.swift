// TemplateGalleryView.swift
// MermaidPad
//
// Searchable built-in template gallery for creating a diagram source.

import SwiftUI

struct TemplateGalleryView: View {

    let templates: [DiagramTemplate]
    let onUseTemplate: (DiagramTemplate) -> Void

    @Environment(\.dismiss) private var dismiss
    @State private var query = ""
    @State private var selectedType: DiagramType?
    @State private var selectedTemplateID: DiagramTemplate.ID?

    private var availableTypes: [DiagramType] {
        Array(Set(templates.map(\.diagramType))).sorted { $0.displayName < $1.displayName }
    }

    private var filteredTemplates: [DiagramTemplate] {
        templates.filter { template in
            let matchesType = selectedType == nil || template.diagramType == selectedType
            let searchText = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
            guard !searchText.isEmpty else { return matchesType }

            let haystack = ([template.name, template.description, template.diagramType.displayName] + template.tags)
                .joined(separator: " ")
                .lowercased()
            return matchesType && haystack.contains(searchText)
        }
    }

    private var selectedTemplate: DiagramTemplate? {
        let id = selectedTemplateID ?? filteredTemplates.first?.id
        return templates.first { $0.id == id }
    }

    var body: some View {
        NavigationSplitView {
            VStack(spacing: 0) {
                filterBar
                List(filteredTemplates, selection: $selectedTemplateID) { template in
                    templateRow(template)
                        .tag(template.id)
                }
                .listStyle(.sidebar)
            }
            .navigationTitle("Templates")
        } detail: {
            if let template = selectedTemplate {
                templateDetail(template)
            } else {
                ContentUnavailableView("No Templates", systemImage: "doc.text.magnifyingglass")
            }
        }
        .frame(minWidth: 860, minHeight: 560)
        .searchable(text: $query, placement: .sidebar)
        .onAppear {
            selectedTemplateID = selectedTemplateID ?? filteredTemplates.first?.id
        }
        .onChange(of: filteredTemplates.map(\.id)) { _, ids in
            if let selectedTemplateID, ids.contains(selectedTemplateID) {
                return
            }
            selectedTemplateID = ids.first
        }
    }

    private var filterBar: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 8) {
                filterButton(title: "All", icon: "square.grid.2x2", isSelected: selectedType == nil) {
                    selectedType = nil
                }

                ForEach(availableTypes) { type in
                    filterButton(title: type.displayName, icon: type.systemImage, isSelected: selectedType == type) {
                        selectedType = type
                    }
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
        }
        .background(.bar)
    }

    private func filterButton(
        title: String,
        icon: String,
        isSelected: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            Label(title, systemImage: icon)
                .font(.caption.weight(.medium))
        }
        .buttonStyle(.bordered)
        .controlSize(.small)
        .tint(isSelected ? .accentColor : .secondary)
    }

    private func templateRow(_ template: DiagramTemplate) -> some View {
        HStack(spacing: 10) {
            Image(systemName: template.diagramType.systemImage)
                .foregroundStyle(Color.accentColor)
                .frame(width: 22)

            VStack(alignment: .leading, spacing: 3) {
                Text(template.name)
                    .font(.subheadline.weight(.medium))
                Text(template.description)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
            }
        }
        .padding(.vertical, 4)
    }

    private func templateDetail(_ template: DiagramTemplate) -> some View {
        VStack(spacing: 0) {
            HStack(alignment: .top, spacing: 14) {
                Image(systemName: template.diagramType.systemImage)
                    .font(.title2)
                    .foregroundStyle(Color.accentColor)
                    .frame(width: 32)

                VStack(alignment: .leading, spacing: 6) {
                    Text(template.name)
                        .font(.title2.weight(.semibold))
                    Text(template.description)
                        .foregroundStyle(.secondary)
                    Text(template.diagramType.displayName)
                        .font(.caption.weight(.medium))
                        .foregroundStyle(Color.accentColor)
                }

                Spacer()

                Button {
                    onUseTemplate(template)
                    dismiss()
                } label: {
                    Label("Use Template", systemImage: "plus.square.on.square")
                }
                .buttonStyle(.borderedProminent)
            }
            .padding(20)

            Divider()

            ScrollView {
                Text(template.mermaidSource)
                    .font(.system(.body, design: .monospaced))
                    .textSelection(.enabled)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(16)
            }
            .background(Color(.textBackgroundColor))
        }
        .navigationTitle(template.name)
    }
}

#Preview {
    TemplateGalleryView(templates: TemplateService.builtInTemplates()) { _ in }
}

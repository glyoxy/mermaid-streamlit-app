// SnippetPanel.swift
// MermaidPad
//
// Slice 3: starter templates and edit fragments shown in the Snippets popover.
// `onInsert` is called with the chosen template source; the caller
// is responsible for dismissing the popover and inserting the text.

import SwiftUI

// MARK: - Snippet model

struct Snippet: Identifiable {
    let id: String
    let name: String
    let description: String
    let systemImage: String
    let source: String

    static let templates: [Snippet] = [.flowchart, .sequence, .classDiagram, .gantt]
    static let fragments: [Snippet] = [.flowNode, .flowEdge, .flowDecision, .flowSubgraph]

    // MARK: Flowchart
    static let flowchart = Snippet(
        id: "flowchart",
        name: "Flowchart",
        description: "Top-down flow with a decision node",
        systemImage: "arrow.triangle.branch",
        source: """
        graph TD
            A[Start] --> B{Decision}
            B -->|Yes| C[Action A]
            B -->|No|  D[Action B]
            C --> E[End]
            D --> E
        """
    )

    // MARK: Sequence diagram
    static let sequence = Snippet(
        id: "sequence",
        name: "Sequence Diagram",
        description: "Three-party request / response exchange",
        systemImage: "arrow.left.arrow.right",
        source: """
        sequenceDiagram
            participant A as Client
            participant B as Server
            participant C as Database
            A->>B: Request
            B->>C: Query
            C-->>B: Result
            B-->>A: Response
        """
    )

    // MARK: Class diagram
    static let classDiagram = Snippet(
        id: "class",
        name: "Class Diagram",
        description: "Two classes with an inheritance relationship",
        systemImage: "rectangle.3.group",
        source: """
        classDiagram
            class Animal {
                +String name
                +int age
                +makeSound() String
            }
            class Dog {
                +String breed
                +fetch() void
            }
            Animal <|-- Dog
        """
    )

    // MARK: Gantt chart
    static let gantt = Snippet(
        id: "gantt",
        name: "Gantt Chart",
        description: "Project timeline with two sections",
        systemImage: "chart.bar.xaxis",
        source: """
        gantt
            title Project Timeline
            dateFormat  YYYY-MM-DD
            section Planning
            Requirements   :a1, 2024-01-01, 14d
            Design         :a2, after a1, 7d
            section Development
            Implementation :b1, after a2, 21d
            Testing        :b2, after b1, 7d
            section Delivery
            Deployment     :c1, after b2, 3d
        """
    )

    // MARK: Flowchart edit fragments

    static let flowNode = Snippet(
        id: "flow-node",
        name: "Node",
        description: "Add a labelled flowchart node",
        systemImage: "rectangle",
        source: "    NEW[New step]"
    )

    static let flowEdge = Snippet(
        id: "flow-edge",
        name: "Edge",
        description: "Connect two existing nodes",
        systemImage: "arrow.right",
        source: "    A --> B"
    )

    static let flowDecision = Snippet(
        id: "flow-decision",
        name: "Decision",
        description: "Add a yes/no branch",
        systemImage: "diamond",
        source: """
            Q{Decision?}
            Q -->|Yes| Y[Yes path]
            Q -->|No| N[No path]
        """
    )

    static let flowSubgraph = Snippet(
        id: "flow-subgraph",
        name: "Subgraph",
        description: "Group related steps",
        systemImage: "rectangle.3.group",
        source: """
            subgraph Group
                G1[First step]
                G2[Second step]
                G1 --> G2
            end
        """
    )
}

// MARK: - SnippetPanel view

struct SnippetPanel: View {

    let onInsert: (String) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {

            Text("Insert snippet")
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)
                .padding(.horizontal, 12)
                .padding(.top, 10)
                .padding(.bottom, 6)

            Divider()

            sectionTitle("Templates")
            snippetList(Snippet.templates)

            Divider()

            sectionTitle("Insert")
            snippetList(Snippet.fragments)

            Spacer(minLength: 8)
        }
        .frame(width: 290)
    }

    private func sectionTitle(_ title: String) -> some View {
        Text(title)
            .font(.caption2.weight(.semibold))
            .foregroundStyle(.secondary)
            .textCase(.uppercase)
            .padding(.horizontal, 12)
            .padding(.top, 8)
            .padding(.bottom, 4)
    }

    private func snippetList(_ snippets: [Snippet]) -> some View {
        ForEach(snippets) { snippet in
            Button {
                onInsert(snippet.source)
            } label: {
                HStack(spacing: 10) {
                    Image(systemName: snippet.systemImage)
                        .font(.body)
                        .foregroundStyle(Color.accentColor)
                        .frame(width: 22, alignment: .center)

                    VStack(alignment: .leading, spacing: 2) {
                        Text(snippet.name)
                            .font(.subheadline.weight(.medium))
                            .foregroundStyle(.primary)
                        Text(snippet.description)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }

                    Spacer()
                }
                .contentShape(Rectangle())
                .padding(.horizontal, 12)
                .padding(.vertical, 9)
            }
            .buttonStyle(.plain)
        }
    }
}

// MARK: - Preview

#Preview {
    SnippetPanel(onInsert: { _ in })
        .padding(4)
}

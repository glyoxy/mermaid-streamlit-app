// TemplateService.swift
// MermaidPad
//
// Local, dependency-free source of built-in Mermaid templates.

import Foundation

enum TemplateService {

    static func builtInTemplates() -> [DiagramTemplate] {
        [
            flowchart,
            sequence,
            classDiagram,
            erDiagram,
            stateDiagram,
            gantt,
            timeline,
            journey,
            mindmap
        ]
    }

    private static let flowchart = DiagramTemplate(
        id: "flowchart-basic",
        name: "Flowchart",
        diagramType: .flowchart,
        description: "A simple process with a decision branch.",
        tags: ["process", "decision", "workflow"],
        mermaidSource: """
        graph TD
            A[Start] --> B{Decision}
            B -->|Yes| C[Action A]
            B -->|No| D[Action B]
            C --> E[Finish]
            D --> E
        """
    )

    private static let sequence = DiagramTemplate(
        id: "sequence-request-response",
        name: "Sequence diagram",
        diagramType: .sequence,
        description: "A client, service, and database request flow.",
        tags: ["api", "request", "system"],
        mermaidSource: """
        sequenceDiagram
            participant User
            participant App
            participant API
            participant DB
            User->>App: Submit request
            App->>API: Validate payload
            API->>DB: Persist record
            DB-->>API: Saved
            API-->>App: Success response
            App-->>User: Show confirmation
        """
    )

    private static let classDiagram = DiagramTemplate(
        id: "class-domain-model",
        name: "Class diagram",
        diagramType: .classDiagram,
        description: "A small domain model with inheritance and composition.",
        tags: ["model", "oop", "domain"],
        mermaidSource: """
        classDiagram
            class Account {
                +String id
                +String email
                +activate()
            }
            class Subscription {
                +String plan
                +Date renewalDate
            }
            class TeamAccount {
                +Int seats
            }
            Account <|-- TeamAccount
            Account "1" *-- "0..1" Subscription
        """
    )

    private static let erDiagram = DiagramTemplate(
        id: "er-orders",
        name: "ER diagram",
        diagramType: .er,
        description: "Customers, orders, and line items.",
        tags: ["database", "entity", "relationship"],
        mermaidSource: """
        erDiagram
            CUSTOMER ||--o{ ORDER : places
            ORDER ||--|{ ORDER_ITEM : contains
            PRODUCT ||--o{ ORDER_ITEM : appears_in

            CUSTOMER {
                string id
                string email
            }
            ORDER {
                string id
                date created_at
            }
            PRODUCT {
                string id
                string name
            }
        """
    )

    private static let stateDiagram = DiagramTemplate(
        id: "state-ticket",
        name: "State diagram",
        diagramType: .stateDiagram,
        description: "A work item lifecycle from open to closed.",
        tags: ["state", "lifecycle", "workflow"],
        mermaidSource: """
        stateDiagram-v2
            [*] --> Open
            Open --> InProgress: start work
            InProgress --> Review: submit
            Review --> InProgress: changes requested
            Review --> Done: approved
            Done --> [*]
        """
    )

    private static let gantt = DiagramTemplate(
        id: "gantt-project-plan",
        name: "Gantt chart",
        diagramType: .gantt,
        description: "A compact project schedule with phases.",
        tags: ["project", "timeline", "schedule"],
        mermaidSource: """
        gantt
            title Project Plan
            dateFormat  YYYY-MM-DD
            section Discovery
            Requirements      :a1, 2026-01-05, 7d
            Design            :a2, after a1, 10d
            section Delivery
            Build             :b1, after a2, 14d
            Test              :b2, after b1, 7d
            Launch            :milestone, after b2, 1d
        """
    )

    private static let timeline = DiagramTemplate(
        id: "timeline-milestones",
        name: "Timeline",
        diagramType: .timeline,
        description: "Milestones grouped by quarter.",
        tags: ["milestones", "roadmap", "history"],
        mermaidSource: """
        timeline
            title Product Milestones
            Q1 : Discovery
               : Prototype
            Q2 : Private beta
               : Usability review
            Q3 : Public launch
               : Feedback cycle
        """
    )

    private static let journey = DiagramTemplate(
        id: "journey-onboarding",
        name: "User journey",
        diagramType: .journey,
        description: "A user onboarding journey with satisfaction scores.",
        tags: ["journey", "ux", "onboarding"],
        mermaidSource: """
        journey
            title New User Onboarding
            section Discover
              Visit site: 4: User
              Read docs: 3: User
            section Start
              Create account: 5: User
              Configure workspace: 3: User
            section Succeed
              Invite teammate: 4: User
              Complete first project: 5: User
        """
    )

    private static let mindmap = DiagramTemplate(
        id: "mindmap-planning",
        name: "Mind map",
        diagramType: .mindmap,
        description: "A planning map for goals, workstreams, and risks.",
        tags: ["brainstorm", "planning", "ideas"],
        mermaidSource: """
        mindmap
          root((Plan))
            Goals
              Outcome A
              Outcome B
            Workstreams
              Research
              Delivery
              Review
            Risks
              Timeline
              Dependencies
        """
    )
}

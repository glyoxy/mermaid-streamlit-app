from __future__ import annotations

import re

PRESET_DIAGRAMS: dict[str, str] = {
    "Flowchart": """graph TD
    A[Start] --> B{Run Mermaid CLI}
    B -->|Success| C[Show preview]
    B -->|Failure| D[Show stderr]
""",
    "Sequence": """sequenceDiagram
    participant U as User
    participant A as App
    participant M as Mermaid CLI
    U->>A: Click Render
    A->>M: Execute mmdc
    M-->>A: PNG/SVG output
    A-->>U: Show preview
""",
    "Class": """classDiagram
    class Renderer {
      +render(text, format)
    }
    class UI {
      +showEditor()
      +showPreview()
    }
    UI --> Renderer : uses
""",
    "State": """stateDiagram-v2
    [*] --> Editing
    Editing --> Rendering : Render click
    Rendering --> Success : Output generated
    Rendering --> Error : Parse/CLI failure
    Success --> Editing : Modify code
    Error --> Editing : Fix diagram
""",
    "Gantt": """gantt
    title Mermaid App Roadmap
    dateFormat  YYYY-MM-DD
    section Core
    Presets and history      :done, a1, 2026-03-01, 2d
    Live preview debounce    :active, a2, 2026-03-03, 2d
    section Next
    Export bundle            :a3, 2026-03-06, 3d
""",
    "Pie": """pie title Render Outcomes
    "Successful renders" : 85
    "Syntax errors" : 10
    "CLI errors" : 5
""",
    "ER": """erDiagram
    DIAGRAM {
      string id
      string source
      string format
    }
    RENDER_RESULT {
      string id
      string diagram_id
      string status
    }
    DIAGRAM ||--o{ RENDER_RESULT : produces
""",
    "User Journey": """journey
    title Mermaid App User Journey
    section Editing
      Open app: 5: User
      Choose preset: 4: User
      Tweak diagram: 4: User
    section Render
      Click render: 5: User
      View output: 5: User
      Download file: 5: User
""",
}

DEFAULT_PRESET_NAME = "Flowchart"
DEFAULT_DIAGRAM = PRESET_DIAGRAMS[DEFAULT_PRESET_NAME]

SNIPPETS: dict[str, str] = {
    "Decision Node": "A{Decision?} -->|Yes| B[Path 1]\nA -->|No| C[Path 2]\n",
    "Service Call": "ServiceA->>ServiceB: request\nServiceB-->>ServiceA: response\n",
    "Subgraph Block": "subgraph GroupName\n  A --> B\nend\n",
    "Note / Comment": "N1[\"Note: capture assumptions and constraints\"]\n",
    "Referral Branch": "D{Referral needed?} -->|Yes| R[Specialist referral]\nD -->|No| M[Manage locally]\n",
    "Escalation Branch": "RISK{Escalation threshold met?} -->|Yes| ESC[Escalate to governance committee]\nRISK -->|No| MON[Monitor and review]\n",
    "Feedback Loop": "OUT[Output] -. feedback .-> REV[Review]\nREV -.-> INP[Input]\n",
    "Legend Block": "subgraph Legend\n  L1[Rectangle: process step]\n  L2{Diamond: decision point}\n  L3[(Round: start or end)]\nend\n",
    "Pre-analytical Section": "subgraph Pre_analytical\n  PRE1[Order and collection]\n  PRE2[Transport and receipt]\nend\n",
    "Analytical Section": "subgraph Analytical\n  AN1[Testing workflow]\n  AN2[Quality checks]\nend\n",
    "Post-analytical Section": "subgraph Post_analytical\n  POST1[Result validation]\n  POST2[Clinical communication]\nend\n",
    "Clinical Review Section": "subgraph Clinical_Review\n  CR1[Specialist assessment]\n  CR2[Diagnosis confirmation]\nend\n",
    "Treatment Section": "subgraph Treatment\n  TX1[Initiate therapy]\n  TX2[Monitor response]\nend\n",
    "Follow-up Section": "subgraph Follow_up\n  FU1[3-month review]\n  FU2[Longitudinal management]\nend\n",
    "Domain Labels": "GP[GP]\nSP[Specialist]\nLAB[Laboratory]\nLIS[LIS]\nPAT[Patient]\nGOV[Governance committee]\n",
}

DIAGRAM_TYPE_HINTS: dict[str, list[str]] = {
    "flowchart": [
        "Use short node labels for readability.",
        "Prefer left-to-right (LR) for wide system diagrams.",
        "Use subgraph blocks to group components.",
    ],
    "sequence": [
        "Keep actor names consistent and short.",
        "Use notes for assumptions instead of long arrows.",
        "Group optional paths with alt/else blocks.",
    ],
    "gantt": [
        "Set dateFormat explicitly.",
        "Split work into sections for readability.",
        "Use short task names and comments for detail.",
    ],
    "class": [
        "Separate fields and methods clearly.",
        "Model only core classes for large systems.",
        "Use inheritance and composition sparingly.",
    ],
    "er": [
        "Keep entity names singular and explicit.",
        "Document relationship cardinality carefully.",
        "Split oversized schemas into multiple diagrams.",
    ],
    "state": [
        "Use concise transition labels.",
        "Keep nested states shallow.",
        "Model one bounded context per diagram.",
    ],
    "journey": [
        "Group steps by journey phase.",
        "Limit each section to key touchpoints.",
        "Use scores consistently across steps.",
    ],
    "pie": [
        "Keep labels short and meaningful.",
        "Avoid too many categories in one chart.",
        "Use complementary explanatory text nearby.",
    ],
    "unknown": [
        "Start with a supported Mermaid diagram keyword on the first line.",
        "Try a preset to bootstrap valid syntax.",
    ],
}


def extract_mermaid_code(text: str) -> str:
    match = re.search(r"```mermaid\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text.strip()


def detect_diagram_type(source: str) -> str:
    cleaned_lines = [line.strip() for line in source.splitlines() if line.strip()]
    if not cleaned_lines:
        return "unknown"

    first = cleaned_lines[0].lower()
    if first.startswith("graph ") or first.startswith("flowchart"):
        return "flowchart"
    if first.startswith("sequencediagram"):
        return "sequence"
    if first.startswith("gantt"):
        return "gantt"
    if first.startswith("classdiagram"):
        return "class"
    if first.startswith("erdiagram"):
        return "er"
    if first.startswith("statediagram"):
        return "state"
    if first.startswith("journey"):
        return "journey"
    if first.startswith("pie"):
        return "pie"
    return "unknown"


def tips_for_diagram(diagram_type: str) -> list[str]:
    return DIAGRAM_TYPE_HINTS.get(diagram_type, DIAGRAM_TYPE_HINTS["unknown"])

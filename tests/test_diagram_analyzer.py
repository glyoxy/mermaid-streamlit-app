import unittest

from app.diagram.analyzer import DiagramAnalyzer
from app.diagram.types import MermaidType


class DiagramAnalyzerTests(unittest.TestCase):
    def test_detect_known_types(self) -> None:
        analyzer = DiagramAnalyzer()
        self.assertEqual(analyzer.detect_type("flowchart TD\nA-->B"), MermaidType.FLOWCHART)
        self.assertEqual(analyzer.detect_type("sequenceDiagram\nA->>B: hi"), MermaidType.SEQUENCE)
        self.assertEqual(analyzer.detect_type("timeline\n title Plan"), MermaidType.TIMELINE)
        self.assertEqual(analyzer.detect_type("mindmap\n root"), MermaidType.MINDMAP)
        self.assertEqual(analyzer.detect_type("xychart-beta\n line [1,2]"), MermaidType.XYCHART)

    def test_analyze_returns_legacy_compatible_shape(self) -> None:
        analyzer = DiagramAnalyzer()
        analysis = analyzer.analyze("flowchart TD\nA-->B\n", "Clinical Pathway")
        self.assertEqual(analysis.mermaid_type, MermaidType.FLOWCHART)
        self.assertTrue(isinstance(analysis.warnings, list))
        self.assertTrue(isinstance(analysis.tips, list))
        self.assertTrue(isinstance(analysis.snippets, dict))
        self.assertTrue(isinstance(analysis.diagnostic_hints, list))

    def test_robust_detection_with_markdown_comments_and_init(self) -> None:
        analyzer = DiagramAnalyzer()
        source = """
Intro text

```mermaid
%% comment
%%{init: {'theme': 'base'}}%%
xychart-beta
  title Throughput
  x-axis [Mon, Tue]
  y-axis Requests 0 --> 300
  line [100, 200]
```
"""
        analysis = analyzer.analyze(source, "General Mermaid")
        self.assertEqual(analysis.mermaid_type, MermaidType.XYCHART)

    def test_priority_type_specific_outputs(self) -> None:
        analyzer = DiagramAnalyzer()
        analysis = analyzer.analyze("timeline\n  section Phase\n  Event A : 2026-01-01\n", "General Mermaid")
        self.assertEqual(analysis.mermaid_type, MermaidType.TIMELINE)
        self.assertTrue(analysis.tips)
        self.assertTrue(analysis.snippets)
        self.assertTrue(analysis.diagnostic_hints)

    def test_priority_type_lint(self) -> None:
        analyzer = DiagramAnalyzer()
        analysis = analyzer.analyze("quadrantChart\n  title Prioritization\n", "General Mermaid")
        self.assertEqual(analysis.mermaid_type, MermaidType.QUADRANT)
        self.assertTrue(any("x-axis" in warning.lower() for warning in analysis.warnings))

    def test_priority_types_no_longer_fallback_unknown(self) -> None:
        analyzer = DiagramAnalyzer()
        fixtures = {
            MermaidType.TIMELINE: "timeline\n  section Plan\n  Kickoff : 2026-01-01\n",
            MermaidType.MINDMAP: "mindmap\n  Root\n    Branch\n",
            MermaidType.QUADRANT: "quadrantChart\n  x-axis low --> high\n  y-axis low --> high\n  quadrant-1 quick wins\n",
            MermaidType.SANKEY: "sankey-beta\n  A,B,10\n",
            MermaidType.REQUIREMENT: "requirementDiagram\n  requirement R1 {\n    id: REQ-1\n    text: x\n  }\n",
            MermaidType.C4: "C4Context\n  Person(user, \"User\")\n  System(app, \"App\")\n  Rel(user, app, \"Uses\")\n",
            MermaidType.KANBAN: "kanban\n  Backlog\n    [Task 1]\n  Done\n    [Task 2]\n",
            MermaidType.PACKET: "packet-beta\n  Packet Ethernet {\n    field dst_mac\n  }\n",
            MermaidType.GITGRAPH: "gitGraph\n  commit id: \"a1\"\n",
            MermaidType.BLOCK: "block-beta\n  block \"Layer\" {\n    A[Svc]\n  }\n",
            MermaidType.ARCHITECTURE: "architecture-beta\n  service api(server)[API]\n",
            MermaidType.RADAR: "radar-beta\n  axis Quality,Speed\n  series A,3,4\n",
            MermaidType.XYCHART: "xychart-beta\n  x-axis [Mon,Tue]\n  y-axis Y 0 --> 10\n  line [2,3]\n",
        }
        for expected_type, source in fixtures.items():
            analysis = analyzer.analyze(source, "General Mermaid")
            self.assertEqual(analysis.mermaid_type, expected_type)
            self.assertTrue(analysis.tips)
            self.assertTrue(analysis.diagnostic_hints)


if __name__ == "__main__":
    unittest.main()

import unittest

from app.presets import detect_diagram_type, extract_mermaid_code, tips_for_diagram


class PresetsTests(unittest.TestCase):
    def test_extract_mermaid_code_from_markdown(self) -> None:
        text = "Intro\n```mermaid\ngraph TD\nA-->B\n```\nEnd"
        self.assertEqual(extract_mermaid_code(text), "graph TD\nA-->B")

    def test_extract_mermaid_code_plain_text(self) -> None:
        text = "graph TD\nA-->B\n"
        self.assertEqual(extract_mermaid_code(text), "graph TD\nA-->B")

    def test_detect_diagram_types(self) -> None:
        self.assertEqual(detect_diagram_type("graph TD\nA-->B"), "flowchart")
        self.assertEqual(detect_diagram_type("sequenceDiagram\nA->>B: hi"), "sequence")
        self.assertEqual(detect_diagram_type("gantt\ntitle plan"), "gantt")
        self.assertEqual(detect_diagram_type("classDiagram\nclass A"), "class")
        self.assertEqual(detect_diagram_type("erDiagram\nA ||--o{ B"), "er")
        self.assertEqual(detect_diagram_type("stateDiagram-v2\n[*] --> A"), "state")

    def test_unknown_type_and_tips(self) -> None:
        self.assertEqual(detect_diagram_type("random text"), "unknown")
        self.assertGreater(len(tips_for_diagram("unknown")), 0)


if __name__ == "__main__":
    unittest.main()

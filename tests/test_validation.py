import unittest

from app.validation import estimate_node_count, run_validation


class ValidationTests(unittest.TestCase):
    def test_node_count_estimate(self) -> None:
        source = "flowchart TD\nA[Start] --> B{Decision}\nB --> C[End]\n"
        self.assertGreaterEqual(estimate_node_count(source), 3)

    def test_unknown_diagram_warning(self) -> None:
        warnings = run_validation("A-->B", "General Mermaid", "unknown")
        self.assertTrue(any("Diagram type not detected" in item for item in warnings))

    def test_domain_specific_warnings(self) -> None:
        clinical = run_validation("flowchart TD\nA[Assessment] --> B[Treatment]\n", "Clinical Pathway", "flowchart")
        self.assertTrue(any("follow-up" in item.lower() for item in clinical))
        governance = run_validation("flowchart TD\nA[Issue] --> B[Review]\n", "Governance / Risk", "flowchart")
        self.assertTrue(any("escalation" in item.lower() for item in governance))
        ai = run_validation("flowchart LR\nA[Data] --> B[Model]\n", "AI System", "flowchart")
        self.assertTrue(any("output" in item.lower() for item in ai))


if __name__ == "__main__":
    unittest.main()

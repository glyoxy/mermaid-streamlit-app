import unittest

from app.generator_ai import build_ai_system_diagram
from app.generator_clinical import build_clinical_pathway
from app.generator_governance import build_governance_flow


class GeneratorTests(unittest.TestCase):
    def test_clinical_builder(self) -> None:
        source = build_clinical_pathway(
            title="Clinical Pathway",
            start_point="Patient presents",
            assessments=["History", "Tests"],
            decision_nodes=["Red flags?"],
            branch_outcomes=["Urgent referral"],
            referrals=["Specialist clinic"],
            treatments=["Treatment plan"],
            follow_up_points=["Follow-up review"],
        )
        self.assertIn("flowchart TD", source)
        self.assertIn("Patient presents", source)
        self.assertIn("Urgent referral", source)

    def test_ai_builder(self) -> None:
        source = build_ai_system_diagram(
            title="AI System",
            data_sources=["LIS", "EHR"],
            storage_layers=["Raw", "Vector"],
            embedding_steps=["Embed"],
            orchestration_layer="Agent layer",
            interfaces=["Clinician UI"],
            outputs=["Output"],
            feedback_loops=["Feedback"],
        )
        self.assertIn("flowchart LR", source)
        self.assertIn("Agent layer", source)
        self.assertIn("Feedback", source)

    def test_governance_builder(self) -> None:
        source = build_governance_flow(
            title="Governance Flow",
            issue_trigger="Issue raised",
            triage_steps=["Triage"],
            review_body="Committee",
            escalation_thresholds=["High risk?"],
            approvals=["Director approval"],
            final_actions=["CAPA"],
        )
        self.assertIn("flowchart TD", source)
        self.assertIn("Committee", source)
        self.assertIn("Escalate to risk owner", source)


if __name__ == "__main__":
    unittest.main()

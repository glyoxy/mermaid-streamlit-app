import unittest

from app.template_registry import (
    DOMAIN_MODES,
    SUPPORTED_TEMPLATE_DIAGRAM_TYPES,
    get_template_by_id,
    load_template_catalog,
    mode_guidance,
    templates_for_mode,
)


class TemplateRegistryTests(unittest.TestCase):
    def test_catalog_loads(self) -> None:
        catalog = load_template_catalog()
        self.assertGreaterEqual(len(catalog), 20)
        self.assertTrue(any(item.template_id == "clinical_gp_assessment_algorithm" for item in catalog))

    def test_mode_filtering(self) -> None:
        catalog = load_template_catalog()
        clinical = templates_for_mode("Clinical Pathway", catalog)
        self.assertTrue(clinical)
        self.assertTrue(all(item.domain_mode == "Clinical Pathway" for item in clinical))

    def test_lookup_and_guidance(self) -> None:
        template = get_template_by_id("ai_rag_architecture")
        self.assertIsNotNone(template)
        self.assertEqual(template.domain_mode, "AI System")
        self.assertIn(template.diagram_type, SUPPORTED_TEMPLATE_DIAGRAM_TYPES)
        for mode in DOMAIN_MODES:
            self.assertTrue(mode_guidance(mode))


if __name__ == "__main__":
    unittest.main()

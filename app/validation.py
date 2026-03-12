from __future__ import annotations

import re


def estimate_node_count(source: str) -> int:
    matches = re.findall(r"\b([A-Za-z][A-Za-z0-9_]*)\s*[\[\{\(]", source)
    return len(set(matches))


def _has_unbalanced_delimiters(source: str) -> bool:
    delimiter_pairs = [("[", "]"), ("{", "}"), ("(", ")")]
    for open_char, close_char in delimiter_pairs:
        if source.count(open_char) != source.count(close_char):
            return True
    return False


def _has_likely_malformed_arrow(source: str) -> bool:
    if "->" not in source:
        return False
    valid_tokens = ("-->", "->>", "-->>", "-.->", "==>")
    if any(token in source for token in valid_tokens):
        return False
    return True


def _has_label_overflow(source: str, max_length: int = 80) -> bool:
    labels = re.findall(r"\[[^\]]+\]|\{[^}]+\}|\([^)]+\)", source)
    return any(len(label) > max_length for label in labels)


def run_validation(source: str, domain_mode: str, diagram_type: str) -> list[str]:
    warnings: list[str] = []
    lower = source.lower()
    node_count = estimate_node_count(source)

    if diagram_type == "unknown":
        warnings.append("Diagram type not detected from the first line. Add a Mermaid type keyword.")
    if _has_unbalanced_delimiters(source):
        warnings.append("Detected unbalanced brackets/braces/parentheses; Mermaid parse may fail.")
    if _has_likely_malformed_arrow(source):
        warnings.append("Detected possible malformed arrows. Check flow connections and arrow syntax.")
    if node_count > 120:
        warnings.append("Large node count detected (>120). Consider splitting into multiple diagrams.")
    if _has_label_overflow(source):
        warnings.append("Some labels appear long and may overflow in PNG exports.")
    if source.count("\n") > 500:
        warnings.append("Very large source detected (>500 lines). Live preview may be slow.")

    if domain_mode == "Clinical Pathway":
        if "start" not in lower and "patient" not in lower:
            warnings.append("Clinical pathway appears to have no explicit start/patient entry node.")
        if "follow" not in lower:
            warnings.append("Clinical pathway appears to have no follow-up step.")

    if domain_mode == "Governance / Risk":
        if "escalat" not in lower:
            warnings.append("Governance flow appears to have no escalation endpoint.")
        if "approv" not in lower:
            warnings.append("Governance flow appears to have no approval checkpoint.")

    if domain_mode == "AI System":
        if not any(token in lower for token in ("output", "inference", "response", "serve")):
            warnings.append("AI system diagram appears to have no output/inference node.")
        if "feedback" not in lower:
            warnings.append("AI system diagram appears to have no feedback loop.")

    if domain_mode == "Project Timeline" and diagram_type != "gantt":
        warnings.append("Project Timeline mode works best with a Gantt diagram.")

    if domain_mode == "Laboratory Workflow":
        if not any(token in lower for token in ("pre-analytical", "analytical", "post-analytical")):
            warnings.append("Laboratory workflow should usually indicate pre/analytical/post-analytical stages.")

    return warnings

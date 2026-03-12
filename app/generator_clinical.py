from __future__ import annotations


def _escape_label(value: str) -> str:
    return value.replace('"', "'").strip()


def _clean_items(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item and item.strip()]


def build_clinical_pathway(
    title: str,
    start_point: str,
    assessments: list[str],
    decision_nodes: list[str],
    branch_outcomes: list[str],
    referrals: list[str],
    treatments: list[str],
    follow_up_points: list[str],
) -> str:
    clean_assessments = _clean_items(assessments)
    clean_decisions = _clean_items(decision_nodes)
    clean_outcomes = _clean_items(branch_outcomes)
    clean_referrals = _clean_items(referrals)
    clean_treatments = _clean_items(treatments)
    clean_followups = _clean_items(follow_up_points)

    safe_title = _escape_label(title or "Clinical Pathway")
    safe_start = _escape_label(start_point or "Patient entry point")

    lines = [
        "flowchart TD",
        f'    T["{safe_title}"] --> S["{safe_start}"]',
    ]

    current = "S"
    for index, assessment in enumerate(clean_assessments, start=1):
        node_id = f"A{index}"
        lines.append(f'    {current} --> {node_id}["{_escape_label(assessment)}"]')
        current = node_id

    for index, decision in enumerate(clean_decisions, start=1):
        decision_id = f"D{index}"
        yes_id = f"DY{index}"
        no_id = f"DN{index}"
        yes_label = _escape_label(clean_outcomes[index - 1] if index - 1 < len(clean_outcomes) else "Proceed")
        lines.append(f'    {current} --> {decision_id}{{{_escape_label(decision)}}}')
        lines.append(f'    {decision_id} -->|Yes| {yes_id}["{yes_label}"]')
        lines.append(f'    {decision_id} -->|No| {no_id}["Review alternative causes"]')
        current = yes_id

    for index, referral in enumerate(clean_referrals, start=1):
        referral_id = f"R{index}"
        lines.append(f'    {current} --> {referral_id}["{_escape_label(referral)}"]')
        current = referral_id

    for index, treatment in enumerate(clean_treatments, start=1):
        treatment_id = f"TX{index}"
        lines.append(f'    {current} --> {treatment_id}["{_escape_label(treatment)}"]')
        current = treatment_id

    for index, followup in enumerate(clean_followups, start=1):
        follow_id = f"F{index}"
        lines.append(f'    {current} --> {follow_id}["{_escape_label(followup)}"]')
        current = follow_id

    lines.append(f'    {current} --> END["Longitudinal review"]')
    return "\n".join(lines) + "\n"

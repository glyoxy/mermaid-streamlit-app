from __future__ import annotations


def _escape_label(value: str) -> str:
    return value.replace('"', "'").strip()


def _clean_items(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item and item.strip()]


def build_governance_flow(
    title: str,
    issue_trigger: str,
    triage_steps: list[str],
    review_body: str,
    escalation_thresholds: list[str],
    approvals: list[str],
    final_actions: list[str],
) -> str:
    safe_title = _escape_label(title or "Governance Workflow")
    safe_trigger = _escape_label(issue_trigger or "Issue raised")
    safe_review_body = _escape_label(review_body or "Review body")

    clean_triage = _clean_items(triage_steps)
    clean_thresholds = _clean_items(escalation_thresholds)
    clean_approvals = _clean_items(approvals)
    clean_actions = _clean_items(final_actions)

    lines = [
        "flowchart TD",
        f'    T["{safe_title}"] --> TRIG["{safe_trigger}"]',
    ]

    current = "TRIG"
    for index, triage in enumerate(clean_triage, start=1):
        triage_id = f"TR{index}"
        lines.append(f'    {current} --> {triage_id}["{_escape_label(triage)}"]')
        current = triage_id

    lines.append(f'    {current} --> RB["{safe_review_body}"]')
    current = "RB"

    for index, threshold in enumerate(clean_thresholds, start=1):
        threshold_id = f"ES{index}"
        escalate_id = f"E{index}"
        monitor_id = f"M{index}"
        lines.append(f'    {current} --> {threshold_id}{{{_escape_label(threshold)}}}')
        lines.append(f'    {threshold_id} -->|Yes| {escalate_id}["Escalate to risk owner"]')
        lines.append(f'    {threshold_id} -->|No| {monitor_id}["Monitor and document"]')
        current = escalate_id

    for index, approval in enumerate(clean_approvals, start=1):
        approval_id = f"AP{index}"
        lines.append(f'    {current} --> {approval_id}["{_escape_label(approval)}"]')
        current = approval_id

    for index, action in enumerate(clean_actions, start=1):
        action_id = f"AC{index}"
        lines.append(f'    {current} --> {action_id}["{_escape_label(action)}"]')
        current = action_id

    lines.append(f'    {current} --> CLOSE["Close-out and lessons learned"]')
    return "\n".join(lines) + "\n"

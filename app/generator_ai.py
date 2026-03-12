from __future__ import annotations


def _escape_label(value: str) -> str:
    return value.replace('"', "'").strip()


def _clean_items(items: list[str]) -> list[str]:
    return [item.strip() for item in items if item and item.strip()]


def build_ai_system_diagram(
    title: str,
    data_sources: list[str],
    storage_layers: list[str],
    embedding_steps: list[str],
    orchestration_layer: str,
    interfaces: list[str],
    outputs: list[str],
    feedback_loops: list[str],
) -> str:
    safe_title = _escape_label(title or "AI System")
    clean_sources = _clean_items(data_sources)
    clean_storage = _clean_items(storage_layers)
    clean_embeddings = _clean_items(embedding_steps)
    safe_orchestration = _escape_label(orchestration_layer or "Orchestration")
    clean_interfaces = _clean_items(interfaces)
    clean_outputs = _clean_items(outputs)
    clean_feedback = _clean_items(feedback_loops)

    lines = [
        "flowchart LR",
        f'    T["{safe_title}"] --> DS1["{_escape_label(clean_sources[0] if clean_sources else "Data source")}"]',
    ]

    current = "DS1"
    for index, source in enumerate(clean_sources[1:], start=2):
        source_id = f"DS{index}"
        lines.append(f'    {current} --> {source_id}["{_escape_label(source)}"]')
        current = source_id

    lines.append(f'    {current} --> ING["Ingest and validation"]')
    current = "ING"

    for index, store in enumerate(clean_storage, start=1):
        store_id = f"ST{index}"
        lines.append(f'    {current} --> {store_id}["{_escape_label(store)}"]')
        current = store_id

    for index, step in enumerate(clean_embeddings, start=1):
        step_id = f"EM{index}"
        lines.append(f'    {current} --> {step_id}["{_escape_label(step)}"]')
        current = step_id

    lines.append(f'    {current} --> ORCH["{safe_orchestration}"]')
    current = "ORCH"

    interface_nodes: list[str] = []
    for index, interface in enumerate(clean_interfaces, start=1):
        interface_id = f"IF{index}"
        lines.append(f'    {current} --> {interface_id}["{_escape_label(interface)}"]')
        interface_nodes.append(interface_id)

    output_nodes: list[str] = []
    for index, output in enumerate(clean_outputs, start=1):
        output_id = f"OUT{index}"
        source_node = interface_nodes[min(index - 1, len(interface_nodes) - 1)] if interface_nodes else current
        lines.append(f'    {source_node} --> {output_id}["{_escape_label(output)}"]')
        output_nodes.append(output_id)

    for index, feedback in enumerate(clean_feedback, start=1):
        feedback_id = f"FB{index}"
        origin = output_nodes[min(index - 1, len(output_nodes) - 1)] if output_nodes else current
        lines.append(f'    {origin} -.-> {feedback_id}["{_escape_label(feedback)}"]')
        lines.append(f"    {feedback_id} -.-> ORCH")

    return "\n".join(lines) + "\n"

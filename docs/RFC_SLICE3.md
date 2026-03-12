# RFC: Slice 3 - Diagram Handler Depth and Type-Aware Intelligence

## Objective

Upgrade handler/analyzer behavior so priority Mermaid families no longer fall back to generic tips/validation, while preserving existing rendering and UI behavior.

## Scope

- Strengthen detection pre-processing:
  - markdown fenced Mermaid extraction
  - blank lines/comments skipping
  - init/config directive skipping
- Add type-aware lint/tips/snippets/diagnostic hints for priority types:
  - timeline, mindmap, quadrant, sankey, requirement, c4, kanban, packet, gitgraph, block, architecture, radar, xychart
- Keep legacy validation as fallback safety net.
- Keep unknown fallback path.
- Surface type-aware hints in diagnostics and snippets in editor.

## Non-goals

- No editor replacement.
- No export redesign.
- No render backend rewrite.
- No multi-document UX.

## File Plan

- `app/diagram/types.py`
  - extend `DiagramAnalysis` payload with snippets + diagnostic hints
- `app/diagram/handlers/base.py`
  - add handler context and depth methods (`lint`, `tips`, `snippets`, `diagnostic_hints`)
- `app/diagram/handlers/*.py`
  - enrich priority handlers with lint/tips/snippets/hints
- `app/diagram/analyzer.py`
  - robust semantic-line detection
  - combine legacy fallback + handler depth outputs
- `app/editor.py`, `app/ui_editor.py`
  - pass type-aware snippets into snippet panel
- `app/ui_diagnostics.py`
  - show type-aware diagnostic hints
- `app/template_registry.py`
  - normalize template diagram types against handler metadata enum values
- tests:
  - strengthen analyzer robustness/type-depth tests


from __future__ import annotations

from dataclasses import dataclass


EDITOR_BACKENDS = ("text_area", "ace")


@dataclass(frozen=True)
class EditorBackendInfo:
    requested: str
    resolved: str
    ace_available: bool
    reason: str | None = None


def detect_ace_available() -> bool:
    try:
        import streamlit_ace  # noqa: F401
    except Exception:
        return False
    return True


def resolve_editor_backend(requested: str, ace_available: bool) -> EditorBackendInfo:
    candidate = requested if requested in EDITOR_BACKENDS else "text_area"
    if candidate == "ace" and not ace_available:
        return EditorBackendInfo(
            requested=requested,
            resolved="text_area",
            ace_available=False,
            reason="streamlit-ace is not installed; using text_area fallback.",
        )
    return EditorBackendInfo(
        requested=requested,
        resolved=candidate,
        ace_available=ace_available,
        reason=None,
    )


def filter_snippets(snippets: dict[str, str], query: str) -> dict[str, str]:
    trimmed = query.strip().lower()
    if not trimmed:
        return dict(snippets)
    return {name: body for name, body in snippets.items() if trimmed in name.lower()}


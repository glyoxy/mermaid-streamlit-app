from __future__ import annotations

import streamlit as st


def render_preview_section(
    has_current_output: bool,
    output_bytes: bytes | None,
    output_format: str,
    preview_zoom: int,
    fit_to_width: bool,
    project_name: str,
    highres_png_bytes: bytes | None,
    export_bundle_bytes: bytes | None,
    export_bundle_name: str | None,
    current_project_json: str,
    source_mmd_bytes: bytes,
    source_md_bytes: bytes,
    render_preview,
    export_mime,
    safe_filename_base,
    on_open_preview,
    on_generate_highres,
    on_generate_bundle,
    auto_open_preview: bool,
    last_preview_opened_key: str | None,
    rendered_key: str | None,
) -> None:
    if not has_current_output or output_bytes is None:
        return

    st.success("Diagram rendered successfully.")
    if output_format in {"svg", "png"}:
        render_preview(output_bytes, output_format, preview_zoom, fit_to_width)
    else:
        st.info("PDF output generated. Use Preview or download buttons below.")

    if auto_open_preview and last_preview_opened_key != rendered_key:
        on_open_preview()

    export_cols = st.columns(4)
    with export_cols[0]:
        st.download_button(
            label=f"Download {output_format.upper()}",
            data=output_bytes,
            file_name=f"{safe_filename_base(project_name)}.{output_format}",
            mime=export_mime(output_format),
        )
    with export_cols[1]:
        st.button("Open in Preview", on_click=on_open_preview)
    with export_cols[2]:
        st.button("Generate High-Res PNG", on_click=on_generate_highres)
    with export_cols[3]:
        st.button("Build Export Bundle", on_click=on_generate_bundle)

    source_cols = st.columns(3)
    with source_cols[0]:
        st.download_button(
            label="Download .mmd",
            data=source_mmd_bytes,
            file_name=f"{safe_filename_base(project_name)}.mmd",
            mime="text/plain",
        )
    with source_cols[1]:
        st.download_button(
            label="Download .md",
            data=source_md_bytes,
            file_name=f"{safe_filename_base(project_name)}.md",
            mime="text/markdown",
        )
    with source_cols[2]:
        st.download_button(
            label="Download Project JSON",
            data=current_project_json,
            file_name=f"{safe_filename_base(project_name)}.merproj.json",
            mime="application/json",
        )

    if highres_png_bytes:
        st.download_button(
            label="Download High-Res PNG",
            data=highres_png_bytes,
            file_name=f"{safe_filename_base(project_name)}-highres.png",
            mime="image/png",
        )

    if export_bundle_bytes and export_bundle_name:
        st.download_button(
            label="Download Export Bundle",
            data=export_bundle_bytes,
            file_name=export_bundle_name,
            mime="application/zip",
        )

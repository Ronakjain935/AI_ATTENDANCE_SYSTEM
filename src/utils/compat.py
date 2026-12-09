import inspect
import re
import streamlit as st


def _streamlit_version_tuple() -> tuple[int, int]:
    """Return (major, minor) for the active Streamlit package."""
    parts = re.findall(r"\d+", getattr(st, "__version__", "0.0"))
    if len(parts) >= 2:
        return int(parts[0]), int(parts[1])
    return (0, 0)


_IS_STREAMLIT_1_40_PLUS = _streamlit_version_tuple() >= (1, 40)
_IMAGE_SUPPORTS_CONTAINER_WIDTH = (
    "use_container_width" in inspect.signature(st.image).parameters
)


def tertiary_button_type() -> str:
    """Return 'tertiary' on Streamlit >= 1.40, falling back to 'secondary'."""
    return "tertiary" if _IS_STREAMLIT_1_40_PLUS else "secondary"


def st_image(image, **kwargs):
    """Render an image across Streamlit versions (< 1.40 vs >= 1.40)."""
    if not _IMAGE_SUPPORTS_CONTAINER_WIDTH and "use_container_width" in kwargs:
        kwargs["use_column_width"] = kwargs.pop("use_container_width")
    return st.image(image, **kwargs)


def audio_input_or_upload(label: str, key: str | None = None):
    """Use st.audio_input when available, otherwise fall back to audio upload."""
    if hasattr(st, "audio_input"):
        return st.audio_input(label, key=key)
    return st.file_uploader(
        f"{label} (upload audio)",
        type=["wav", "mp3", "m4a", "ogg"],
        key=key,
    )

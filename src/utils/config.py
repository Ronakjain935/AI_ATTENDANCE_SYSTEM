import os
import streamlit as st

def get_app_live_url() -> str:
    """
    Returns the real live deployment URL of the application.
    Supports override via streamlit secrets or environment variable.
    """
    if "APP_LIVE_URL" in st.secrets:
        url = str(st.secrets["APP_LIVE_URL"]).strip()
    elif "APP_URL" in st.secrets:
        url = str(st.secrets["APP_URL"]).strip()
    elif os.environ.get("APP_LIVE_URL"):
        url = os.environ.get("APP_LIVE_URL").strip()
    else:
        url = "https://aiattendancesystemgit-h.streamlit.app"
    
    # Ensure scheme
    if not url.startswith("http://") and not url.startswith("https://"):
        url = f"https://{url}"
    return url.rstrip("/")

def get_app_domain() -> str:
    """
    Returns the clean domain name (without https:// and trailing slash).
    """
    url = get_app_live_url()
    return url.replace("https://", "").replace("http://", "").split("/")[0]

def get_auth_redirect_url(portal: str | None = None) -> str:
    """
    Return the current app URL for Supabase Auth email redirects.
    Uses the active request Host header when available so local runs redirect to localhost.
    """
    base_url = None
    try:
        headers = getattr(st.context, "headers", None)
        host = headers.get("Host") if headers else None
        if host:
            scheme = "http" if host.startswith(("localhost", "127.0.0.1")) else "https"
            base_url = f"{scheme}://{host}".rstrip("/")
    except Exception:
        base_url = None

    if not base_url:
        base_url = get_app_live_url()

    if portal in ("teacher", "student"):
        return f"{base_url}/?portal={portal}"
    return base_url


APP_LIVE_URL = get_app_live_url()
APP_DOMAIN = get_app_domain()

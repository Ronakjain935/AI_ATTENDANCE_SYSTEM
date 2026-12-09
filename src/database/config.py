import streamlit as st
from supabase import Client, ClientOptions, create_client
from supabase_auth._sync.storage import SyncSupportedStorage

_AUTH_STORAGE_PREFIX = "_sb_auth:"
_CLIENT_STATE_KEY = "_supabase_client"


class _StreamlitSessionStorage(SyncSupportedStorage):
    """Per-session auth storage backed by Streamlit session_state."""

    def get_item(self, key: str):
        return st.session_state.get(f"{_AUTH_STORAGE_PREFIX}{key}")

    def set_item(self, key: str, value: str) -> None:
        st.session_state[f"{_AUTH_STORAGE_PREFIX}{key}"] = value

    def remove_item(self, key: str) -> None:
        st.session_state.pop(f"{_AUTH_STORAGE_PREFIX}{key}", None)


def _load_credentials() -> tuple[str, str]:
    try:
        url = str(st.secrets["SUPABASE_URL"]).strip()
        key = str(st.secrets["SUPABASE_KEY"]).strip()
        return url, key
    except KeyError as e:
        st.error(
            f"❌ **Missing Secret: {e}**\n\n"
            "Your app requires Supabase credentials to run.\n\n"
            "Add your secrets in `.streamlit/secrets.toml` (or Streamlit Cloud Settings -> Secrets):\n"
            "```toml\n"
            'SUPABASE_URL = "https://your-project.supabase.co"\n'
            'SUPABASE_KEY = "your-publishable-or-anon-key"\n'
            "```"
        )
        st.stop()


def get_supabase_client() -> Client:
    """Return an isolated Supabase client scoped to the current Streamlit session."""
    if _CLIENT_STATE_KEY not in st.session_state:
        url, key = _load_credentials()
        try:
            options = ClientOptions(
                storage=_StreamlitSessionStorage(),
                auto_refresh_token=True,
                persist_session=True,
            )
            st.session_state[_CLIENT_STATE_KEY] = create_client(url, key, options=options)
        except Exception as e:
            st.error(f"❌ **Supabase Connection Error:** {e}")
            st.stop()
    return st.session_state[_CLIENT_STATE_KEY]


def reset_supabase_client() -> None:
    """Clear the cached per-session Supabase client and stored auth tokens."""
    st.session_state.pop(_CLIENT_STATE_KEY, None)
    for k in list(st.session_state.keys()):
        if isinstance(k, str) and k.startswith(_AUTH_STORAGE_PREFIX):
            st.session_state.pop(k, None)


class _SupabaseSessionProxy:
    """Proxy that forwards calls to the active Streamlit session's Supabase client."""

    def __getattr__(self, name: str):
        return getattr(get_supabase_client(), name)


supabase: Client = _SupabaseSessionProxy()  # type: ignore[assignment]

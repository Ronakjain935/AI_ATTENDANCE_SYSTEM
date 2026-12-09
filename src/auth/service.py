import streamlit as st
from src.database.config import reset_supabase_client, supabase


def _clear_data_cache() -> None:
    try:
        st.cache_data.clear()
    except Exception:
        pass


def get_current_user():
    """Return the verified Supabase Auth user for this session, or None."""
    try:
        session = supabase.auth.get_session()
        if not session or not getattr(session, "access_token", None):
            return None
        user_resp = supabase.auth.get_user(session.access_token)
        return getattr(user_resp, "user", None)
    except Exception as e:
        msg = str(e).lower()
        status = getattr(e, "status", None)
        if status in (401, 403) or any(
            tok in msg for tok in ("invalid jwt", "jwt expired", "token is expired", "bad_jwt", "user not found")
        ):
            reset_supabase_client()
            return None
        # For transient network/timeout errors, keep stored session if available
        try:
            session = supabase.auth.get_session()
            return getattr(session, "user", None) if session else None
        except Exception:
            return None


def sign_in_with_email(email: str, password: str):
    """Authenticate an existing Supabase Auth user via email and password."""
    response = supabase.auth.sign_in_with_password(
        {"email": email.strip(), "password": password}
    )
    _clear_data_cache()
    return response


def sign_up_with_email(
    email: str,
    password: str,
    metadata: dict | None = None,
    email_redirect_to: str | None = None,
):
    """Register a new Supabase Auth user via email and password."""
    payload: dict = {"email": email.strip(), "password": password}
    options: dict = {}
    if metadata:
        options["data"] = metadata
    if email_redirect_to:
        options["email_redirect_to"] = email_redirect_to
    if options:
        payload["options"] = options
    response = supabase.auth.sign_up(payload)
    _clear_data_cache()
    return response


def sign_out() -> None:
    """Sign out of Supabase Auth and clear all session and cached state."""
    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    reset_supabase_client()
    _clear_data_cache()
    for key in (
        "is_logged_in",
        "user_role",
        "auth_user_id",
        "auth_email",
        "teacher_data",
        "student_data",
        "login_type",
        "teacher_login_type",
        "pending_join_code",
        "attendance_images",
        "voice_attendance_results",
    ):
        st.session_state.pop(key, None)


def get_teacher_profile(user_id: str):
    """Fetch the teacher row linked to auth user_id."""
    res = (
        supabase.table("teachers")
        .select("*")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return res.data[0] if res.data else None


def create_teacher_profile(user_id: str, username: str, name: str):
    """Create the teacher row for the authenticated user."""
    res = (
        supabase.table("teachers")
        .insert(
            {
                "user_id": user_id,
                "username": username.strip().lower(),
                "name": name.strip(),
            }
        )
        .execute()
    )
    _clear_data_cache()
    return res.data[0] if res.data else None


def get_student_profile(user_id: str):
    """Fetch the student row linked to auth user_id."""
    res = (
        supabase.table("students")
        .select("*")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return res.data[0] if res.data else None


def create_student_profile(
    user_id: str,
    name: str,
    face_embedding=None,
    voice_embedding=None,
):
    """Create the student biometric profile row for the authenticated user."""
    res = (
        supabase.table("students")
        .insert(
            {
                "user_id": user_id,
                "name": name.strip(),
                "face_embedding": face_embedding,
                "voice_embedding": voice_embedding,
            }
        )
        .execute()
    )
    _clear_data_cache()
    return res.data[0] if res.data else None

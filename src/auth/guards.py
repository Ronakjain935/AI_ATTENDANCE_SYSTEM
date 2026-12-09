from contextvars import ContextVar
import streamlit as st
from src.auth.service import (
    create_teacher_profile,
    get_current_user,
    get_student_profile,
    get_teacher_profile,
    sign_out,
)

_RUN_AUTH_CACHE: ContextVar[tuple | None] = ContextVar("_RUN_AUTH_CACHE", default=None)


def begin_auth_run():
    """Reset per-run auth verification cache at the start of a script run."""
    return _RUN_AUTH_CACHE.set(None)


def end_auth_run(token) -> None:
    """Restore per-run auth verification cache at the end of a script run."""
    _RUN_AUTH_CACHE.reset(token)


def sync_auth_session(force: bool = False):
    """
    Validate the active Supabase Auth session and hydrate st.session_state.
    Returns (auth_user, role, profile) or (None, None, None) when unauthenticated.
    """
    if not force:
        cached = _RUN_AUTH_CACHE.get()
        if cached is not None:
            return cached

    auth_user = get_current_user()
    if not auth_user:
        st.session_state.pop("auth_user_id", None)
        st.session_state.pop("auth_email", None)
        st.session_state.pop("teacher_data", None)

        # Preserve direct FaceID biometric student session when no Supabase Auth JWT is active
        if st.session_state.get("user_role") == "student" and st.session_state.get("student_data"):
            st.session_state["is_logged_in"] = True
            result = (None, "student", st.session_state["student_data"])
            _RUN_AUTH_CACHE.set(result)
            return result

        st.session_state["is_logged_in"] = False
        st.session_state.pop("user_role", None)
        st.session_state.pop("student_data", None)
        result = (None, None, None)
        _RUN_AUTH_CACHE.set(result)
        return result

    uid = str(auth_user.id)
    st.session_state["is_logged_in"] = True
    st.session_state["auth_user_id"] = uid
    st.session_state["auth_email"] = getattr(auth_user, "email", "") or ""

    try:
        teacher_profile = get_teacher_profile(uid)
    except Exception as e:
        err_msg = str(e)
        if "42703" in err_msg or "user_id does not exist" in err_msg:
            st.error(
                "**Database Migration Required (`user_id` column missing)**\n\n"
                "Your Supabase project (`vbsjgowhvuyuwdfbcoef`) is missing the `user_id` "
                "column and RLS policies required for Supabase Auth.\n\n"
                "Open your **Supabase Dashboard -> SQL Editor**, run the migration script "
                "(or `ALTER TABLE public.teachers / students ADD COLUMN user_id ...` + RLS policies from `schema.sql`), "
                "then refresh this page."
            )
            st.stop()
        raise

    if teacher_profile:
        st.session_state["user_role"] = "teacher"
        st.session_state["teacher_data"] = teacher_profile
        st.session_state.pop("student_data", None)
        result = (auth_user, "teacher", teacher_profile)
        _RUN_AUTH_CACHE.set(result)
        return result

    try:
        student_profile = get_student_profile(uid)
    except Exception as e:
        err_msg = str(e)
        if "42703" in err_msg or "user_id does not exist" in err_msg:
            st.error(
                "**Database Migration Required (`user_id` column missing)**\n\n"
                "Your Supabase project is missing the `user_id` column on `public.students`. "
                "Run the Auth + RLS SQL migration in your Supabase SQL Editor and refresh."
            )
            st.stop()
        raise
    if student_profile:
        st.session_state["user_role"] = "student"
        st.session_state["student_data"] = student_profile
        st.session_state.pop("teacher_data", None)
        result = (auth_user, "student", student_profile)
        _RUN_AUTH_CACHE.set(result)
        return result

    # Auto-provision teacher profile on first verified login if signup metadata requested it
    meta = getattr(auth_user, "user_metadata", None) or {}
    if meta.get("signup_role") == "teacher" and meta.get("username") and meta.get("full_name"):
        try:
            teacher_profile = create_teacher_profile(
                user_id=uid,
                username=meta["username"],
                name=meta["full_name"],
            )
            if teacher_profile:
                st.session_state["user_role"] = "teacher"
                st.session_state["teacher_data"] = teacher_profile
                result = (auth_user, "teacher", teacher_profile)
                _RUN_AUTH_CACHE.set(result)
                return result
        except Exception:
            pass

    st.session_state.pop("user_role", None)
    st.session_state.pop("teacher_data", None)
    st.session_state.pop("student_data", None)
    result = (auth_user, None, None)
    _RUN_AUTH_CACHE.set(result)
    return result


def require_auth(required_role: str | None = None):
    """
    Route guard for protected screens.
    Returns (auth_user, profile) when authorized for required_role.
    If unauthorized or wrong role, renders a protection notice and returns (None, None).
    """
    join_code = st.query_params.get("join-code")
    if join_code:
        st.session_state["pending_join_code"] = join_code

    auth_user, active_role, profile = sync_auth_session()
    if not auth_user:
        return None, None

    if required_role and active_role and active_role != required_role:
        expected_label = "Instructor Console" if required_role == "teacher" else "Student Portal"
        current_label = "Instructor" if active_role == "teacher" else "Student"
        st.warning(
            f"Access denied: your account is registered as **{current_label}** "
            f"and cannot access the **{expected_label}**."
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button(f"Go to My {current_label} Portal", type="primary", use_container_width=True):
                st.session_state["login_type"] = active_role
                st.rerun()
        with c2:
            if st.button("Sign Out & Switch Account", type="secondary", use_container_width=True):
                sign_out()
                st.session_state["login_type"] = required_role
                st.rerun()
        st.stop()

    return auth_user, profile

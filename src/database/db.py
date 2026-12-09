import streamlit as st
from src.database.config import supabase


def clear_db_cache() -> None:
    try:
        st.cache_data.clear()
    except Exception:
        pass


def _auth_scope() -> str:
    """Return the active auth user id to isolate @st.cache_data per user."""
    return str(st.session_state.get("auth_user_id") or "anon")


def check_teacher_exists(username: str) -> bool:
    response = (
        supabase.table("teachers")
        .select("username")
        .eq("username", username.strip().lower())
        .execute()
    )
    return len(response.data or []) > 0


@st.cache_data(ttl=15, show_spinner=False)
def _get_all_students_cached(_scope: str):
    response = supabase.table("students").select("*").execute()
    return response.data


def get_all_students():
    return _get_all_students_cached(_auth_scope())


def create_student(new_name, face_embedding=None, voice_embedding=None, user_id=None):
    uid = user_id or st.session_state.get("auth_user_id")
    data = {
        "name": new_name,
        "face_embedding": face_embedding,
        "voice_embedding": voice_embedding,
    }
    if uid:
        data["user_id"] = uid
    response = supabase.table("students").insert(data).execute()
    clear_db_cache()
    return response.data


def create_subject(subject_code, name, section, teacher_id):
    data = {
        "subject_code": subject_code,
        "name": name,
        "section": section,
        "teacher_id": teacher_id,
    }
    response = supabase.table("subjects").insert(data).execute()
    clear_db_cache()
    return response.data


@st.cache_data(ttl=15, show_spinner=False)
def _get_teacher_subjects_cached(_scope: str, teacher_id=None):
    if not teacher_id:
        return []
    try:
        response = (
            supabase.table("subjects")
            .select("*, subject_students(count), attendance_logs(timestamp)")
            .eq("teacher_id", teacher_id)
            .execute()
        )
        subjects = response.data or []
        for sub in subjects:
            sub["total_students"] = (
                sub.get("subject_students", [{}])[0].get("count", 0)
                if sub.get("subject_students")
                else 0
            )
            attendance = sub.get("attendance_logs", [])
            sub["total_classes"] = (
                len(set(log["timestamp"] for log in attendance)) if attendance else 0
            )
            sub.pop("subject_students", None)
            sub.pop("subject_student", None)
            sub.pop("attendance_logs", None)
        return subjects
    except Exception:
        try:
            res = (
                supabase.table("subjects")
                .select("*")
                .eq("teacher_id", teacher_id)
                .execute()
            )
            subjects = res.data or []
            for sub in subjects:
                sub["total_students"] = 0
                sub["total_classes"] = 0
            return subjects
        except Exception:
            return []


def get_teacher_subjects(teacher_id=None):
    return _get_teacher_subjects_cached(_auth_scope(), teacher_id)


def enroll_student_to_subject(student_id, subject_id):
    data = {"student_id": student_id, "subject_id": subject_id}
    response = supabase.table("subject_students").insert(data).execute()
    clear_db_cache()
    return response.data


def unenroll_student_to_subject(student_id, subject_id):
    response = (
        supabase.table("subject_students")
        .delete()
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .execute()
    )
    clear_db_cache()
    return response.data


@st.cache_data(ttl=15, show_spinner=False)
def _get_student_subjects_cached(_scope: str, student_id):
    try:
        response = (
            supabase.table("subject_students")
            .select("*, subjects(*)")
            .eq("student_id", student_id)
            .execute()
        )
        return response.data or []
    except Exception:
        return []


def get_student_subjects(student_id):
    return _get_student_subjects_cached(_auth_scope(), student_id)


@st.cache_data(ttl=15, show_spinner=False)
def _get_enrolled_students_cached(_scope: str, subject_id):
    try:
        response = (
            supabase.table("subject_students")
            .select("*, students(*)")
            .eq("subject_id", subject_id)
            .execute()
        )
        return response.data or []
    except Exception:
        return []


def get_enrolled_students_for_subject(subject_id):
    return _get_enrolled_students_cached(_auth_scope(), subject_id)


@st.cache_data(ttl=15, show_spinner=False)
def _get_student_attendance_cached(_scope: str, student_id):
    response = (
        supabase.table("attendance_logs")
        .select("*, subjects(*)")
        .eq("student_id", student_id)
        .execute()
    )
    return response.data


def get_student_attendance(student_id):
    return _get_student_attendance_cached(_auth_scope(), student_id)


def create_attendance(logs):
    response = supabase.table("attendance_logs").insert(logs).execute()
    clear_db_cache()
    return response.data


@st.cache_data(ttl=15, show_spinner=False)
def _get_attendance_for_teacher_cached(_scope: str, teacher_id=None):
    if not teacher_id:
        return []
    try:
        response = (
            supabase.table("attendance_logs")
            .select("*, subjects!inner(*)")
            .eq("subjects.teacher_id", teacher_id)
            .execute()
        )
        return response.data or []
    except Exception:
        return []


def get_attendance_for_teacher(teacher_id=None):
    return _get_attendance_for_teacher_cached(_auth_scope(), teacher_id)


def delete_attendance_session(timestamp_str, subject_id):
    response = (
        supabase.table("attendance_logs")
        .delete()
        .eq("timestamp", timestamp_str)
        .eq("subject_id", subject_id)
        .execute()
    )
    clear_db_cache()
    return response.data


def delete_all_attendance_for_teacher(teacher_id):
    try:
        teacher_subjects = (
            supabase.table("subjects")
            .select("subject_id")
            .eq("teacher_id", teacher_id)
            .execute()
        )
        if teacher_subjects.data:
            sids = [s["subject_id"] for s in teacher_subjects.data]
            response = (
                supabase.table("attendance_logs")
                .delete()
                .in_("subject_id", sids)
                .execute()
            )
            clear_db_cache()
            return response.data
    except Exception:
        pass
    clear_db_cache()
    return []


def delete_subject(subject_id):
    try:
        response = (
            supabase.table("subjects")
            .delete()
            .eq("subject_id", subject_id)
            .execute()
        )
        clear_db_cache()
        return response.data
    except Exception:
        return None

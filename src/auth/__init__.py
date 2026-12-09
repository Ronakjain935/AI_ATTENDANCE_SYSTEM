from src.auth.guards import require_auth, sync_auth_session
from src.auth.service import (
    create_student_profile,
    create_teacher_profile,
    get_current_user,
    get_student_profile,
    get_teacher_profile,
    sign_in_with_email,
    sign_out,
    sign_up_with_email,
)

__all__ = [
    "create_student_profile",
    "create_teacher_profile",
    "get_current_user",
    "get_student_profile",
    "get_teacher_profile",
    "require_auth",
    "sign_in_with_email",
    "sign_out",
    "sign_up_with_email",
    "sync_auth_session",
]

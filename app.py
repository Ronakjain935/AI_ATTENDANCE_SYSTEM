import streamlit as st


def main():
    st.set_page_config(
        page_title='SnapClass - Making Attendance faster using AI',
        page_icon="https://i.ibb.co/YTYGn5qV/logo.png",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    from src.auth.guards import begin_auth_run, end_auth_run, sync_auth_session
    from src.components.dialog_auto_enroll import auto_enroll_dialog
    from src.database.config import supabase
    from src.screens.home_screen import home_screen
    from src.screens.student_screen import student_screen
    from src.screens.teacher_screen import teacher_screen

    # Handle Supabase Auth email-confirmation callback (?code=... / ?portal=...)
    portal_param = st.query_params.get('portal')
    if portal_param in ('teacher', 'student'):
        st.session_state['login_type'] = portal_param
        st.query_params.pop('portal', None)

    auth_code = st.query_params.get('code')
    if auth_code:
        try:
            supabase.auth.exchange_code_for_session({"auth_code": auth_code})
            st.toast("Email confirmed and signed in!")
        except Exception:
            st.session_state['auth_confirmed_notice'] = (
                "Your email is confirmed! Please sign in with your email and password."
            )
        st.query_params.pop('code', None)
        st.rerun()

    run_token = begin_auth_run()
    try:
        # Synchronize session_state with verified Supabase Auth session once per run
        auth_user, active_role, profile = sync_auth_session(force=True)

        join_code = st.query_params.get('join-code')
        if join_code:
            st.session_state['pending_join_code'] = join_code
            if st.session_state.get('login_type') != 'student':
                st.session_state['login_type'] = 'student'
                st.rerun()

        if 'login_type' not in st.session_state:
            st.session_state['login_type'] = None

        if st.session_state.get('auth_confirmed_notice') and not auth_user:
            st.info(st.session_state.pop('auth_confirmed_notice'))

        match st.session_state['login_type']:
            case 'teacher':
                teacher_screen()
            case 'student':
                student_screen()
            case None:
                home_screen()

        # Protected auto-enroll dialog: runs once authenticated as a student (via FaceID/profile)
        pending_code = st.session_state.get('pending_join_code')
        if (
            pending_code
            and active_role == 'student'
            and st.session_state.get('is_logged_in')
            and st.session_state.get('student_data')
        ):
            st.session_state.pop('pending_join_code', None)
            auto_enroll_dialog(pending_code)
    finally:
        end_auth_run(run_token)


if __name__ == '__main__':
    main()

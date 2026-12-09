import streamlit as st
from PIL import Image
import numpy as np
import time
from datetime import datetime

from src.ui.base_layout import style_page_background, style_base_layout
from src.components.header import header_dashboard
from src.database.db import (
    get_student_subjects,
    get_student_attendance,
    unenroll_student_to_subject,
)
from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card
from src.utils.compat import audio_input_or_upload, tertiary_button_type
from src.auth.guards import require_auth
from src.auth.service import (
    create_student_profile,
    sign_in_with_email,
    sign_out,
    sign_up_with_email,
)
from src.utils.config import get_auth_redirect_url

def student_dashboard():
    auth_user, student_data = require_auth("student")
    if not auth_user:
        student_auth_gate()
        return
    if not student_data:
        student_biometric_onboarding(auth_user)
        return
    student_id = student_data['student_id']
    student_name = student_data.get('name', 'Student')
    initials = "".join([part[0] for part in student_name.split()][:2]).upper() if student_name else "ST"
    today_str = datetime.now().strftime("%A, %b %d, %Y")

    # Fixed Dashboard Header
    top_c1, top_c2 = st.columns([3, 1], vertical_alignment='center')
    with top_c1:
        header_dashboard(page_title="Student Portal", user_name=student_name, role="Student")
    with top_c2:
        if st.button("Log Out", type='secondary', key='student_logout_btn', use_container_width=True):
            sign_out()
            st.rerun()

    with st.spinner('Loading enrolled courses...'):
        subjects = get_student_subjects(student_id) or []
        logs = get_student_attendance(student_id) or []

    stats_map = {}
    total_attended_all = 0
    total_sessions_all = 0

    for log in logs:
        sid = log['subject_id']
        if sid not in stats_map:
            stats_map[sid] = {"total": 0, "attended": 0}
        stats_map[sid]['total'] += 1
        total_sessions_all += 1
        if log.get('is_present'):
            stats_map[sid]['attended'] += 1
            total_attended_all += 1

    total_missed_all = total_sessions_all - total_attended_all
    overall_attendance_pct = int((total_attended_all / total_sessions_all * 100)) if total_sessions_all > 0 else 100
    pct_color = "#218739" if overall_attendance_pct >= 75 else ("#B7791F" if overall_attendance_pct >= 60 else "#C53030")

    # STUDENT IDENTITY CARD (High Contrast, Classic Academic Card)
    id_card_html = f"""<div style="background: #FFFFFF; border: 1px solid #D9DEE7; border-radius: 12px; padding: 1.5rem; margin-top: 1.25rem; margin-bottom: 1.75rem; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);">
<div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 14px; border-bottom: 1px solid #D9DEE7; padding-bottom: 14px; margin-bottom: 16px;">
<div style="display: flex; align-items: center; gap: 14px;">
<div style="width: 48px; height: 48px; border-radius: 10px; background: #172B4D; color: #FFFFFF; font-weight: 800; font-size: 1.15rem; display: flex; align-items: center; justify-content: center; font-family: 'Plus Jakarta Sans', sans-serif;">
{initials}
</div>
<div>
<div style="font-size: 0.72rem; font-weight: 700; color: #218739; text-transform: uppercase; letter-spacing: 0.06em;">
● VERIFIED BIOMETRIC IDENTITY
</div>
<h2 style="font-size: 1.45rem; font-weight: 800; color: #172B4D; margin: 2px 0 2px 0;">{student_name}</h2>
<span style="font-size: 0.78rem; font-weight: 600; color: #667085;">STUDENT ID: #{student_id} &bull; {today_str}</span>
</div>
</div>

<div style="text-align: right;">
<div style="font-size: 2.3rem; font-weight: 800; color: {pct_color}; font-family: 'Plus Jakarta Sans', sans-serif; line-height: 1;">
{overall_attendance_pct}%
</div>
<span style="font-size: 0.74rem; font-weight: 700; color: #667085; text-transform: uppercase; letter-spacing: 0.04em;">
OVERALL ATTENDANCE
</span>
</div>
</div>

<div style="margin-bottom: 14px;">
<div style="display: flex; justify-content: space-between; font-size: 0.72rem; font-weight: 600; color: #667085; margin-bottom: 4px;">
<span>◯ 75% ACADEMIC BENCHMARK</span>
<span>100% MAXIMUM</span>
</div>
<div style="height: 7px; width: 100%; background: #F0EFEA; border-radius: 999px; overflow: hidden;">
<div style="height: 100%; width: {min(max(overall_attendance_pct, 0), 100)}%; background: {pct_color}; border-radius: 999px;"></div>
</div>
</div>

<div class="snap-kpi-grid-3" style="border-top: 1px solid #D9DEE7; padding-top: 12px;">
<div>
<span style="font-size: 0.74rem; font-weight: 600; color: #667085; display: block; text-transform: uppercase;">Classes Attended</span>
<strong style="font-size: 1.3rem; color: #218739; font-family: 'Plus Jakarta Sans', sans-serif;">{total_attended_all} <span style="font-size: 0.85rem; font-weight: 500; color: #667085;">classes</span></strong>
</div>
<div>
<span style="font-size: 0.74rem; font-weight: 600; color: #667085; display: block; text-transform: uppercase;">Classes Missed</span>
<strong style="font-size: 1.3rem; color: #C53030; font-family: 'Plus Jakarta Sans', sans-serif;">{total_missed_all} <span style="font-size: 0.85rem; font-weight: 500; color: #667085;">classes</span></strong>
</div>
<div>
<span style="font-size: 0.74rem; font-weight: 600; color: #667085; display: block; text-transform: uppercase;">Registered Subjects</span>
<strong style="font-size: 1.3rem; color: #172B4D; font-family: 'Plus Jakarta Sans', sans-serif;">{len(subjects)}</strong>
</div>
</div>
</div>"""
    st.markdown(id_card_html, unsafe_allow_html=True)

    # SUBJECT TILES SECTION
    c1, c2 = st.columns([3, 1], vertical_alignment='center')
    with c1:
        st.markdown("""<div>
<h3 style="font-size: 1.3rem; font-weight: 700; color: #172B4D; margin: 0 0 2px 0;">My Registered Subject Tiles</h3>
<p style="color: #667085; font-size: 0.86rem; margin: 0;">Classroom subjects and your real-time attendance standing.</p>
</div>""", unsafe_allow_html=True)
    with c2:
        if st.button('➕ Join Course', type='primary', use_container_width=True):
            enroll_dialog()

    st.write("")

    if subjects:
        cols = st.columns(2)
        for i, sub_node in enumerate(subjects):
            sub = sub_node.get('subjects')
            if not sub:
                continue
            sid = sub.get('subject_id')
            stats = stats_map.get(sid, {"total": 0, "attended": 0})
            sub_pct = int(stats['attended'] / stats['total'] * 100) if stats['total'] > 0 else 100

            def unenroll_button():
                if st.button("Drop Course", type=tertiary_button_type(), use_container_width=True, key=f"unenroll_{sid}"):
                    unenroll_student_to_subject(student_id, sid)
                    st.toast(f'Unenrolled from {sub["name"]}')
                    st.rerun()

            with cols[i % 2]:
                subject_card(
                    name=sub['name'],
                    code=sub['subject_code'],
                    section=sub['section'],
                    stats=[
                        ('Sessions', f"{stats['attended']} / {stats['total']} Classes"),
                    ],
                    footer_callback=unenroll_button,
                    progress_pct=sub_pct,
                    tile_index=i + 1
                )
    else:
        empty_box = """<div style="background: #FFFFFF; border: 1.5px dashed #D9DEE7; border-radius: 12px; padding: 2.5rem 1.5rem; text-align: center; margin: 1rem 0;">
<div style="font-size: 2.2rem; margin-bottom: 0.75rem;">📚</div>
<h4 style="font-size: 1.15rem; font-weight: 700; color: #172B4D; margin: 0 0 4px 0;">No subjects enrolled yet</h4>
<p style="color: #667085; font-size: 0.88rem; max-width: 440px; margin: 0 auto 1.25rem auto;">
You haven't joined any classes. Click the button below to enroll using your instructor's course code.
</p>
</div>"""
        st.markdown(empty_box, unsafe_allow_html=True)
        btn_c1, btn_c2, btn_c3 = st.columns([1, 1.4, 1])
        with btn_c2:
            if st.button('➕ Join Your First Course', type='primary', use_container_width=True, key="empty_enroll_btn"):
                enroll_dialog()


def student_biometric_onboarding(auth_user):
    c1, c2 = st.columns([3, 1], vertical_alignment='center')
    with c1:
        header_dashboard(page_title="Student Biometric Enrollment", user_name=getattr(auth_user, "email", None), role="Student")
    with c2:
        if st.button("Sign Out", type='secondary', key='student_onboard_signout', use_container_width=True):
            sign_out()
            st.rerun()

    st.write("")
    with st.container(border=True):
        st.markdown("""<div style="margin-bottom: 12px;">
<div style="display: inline-block; background: #EAF6ED; color: #218739; border: 1px solid #BFE3C7; padding: 2px 8px; border-radius: 4px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; margin-bottom: 6px;">
Biometric Profile Setup
</div>
<h3 style="font-size: 1.3rem; font-weight: 800; color: #172B4D; margin: 0 0 4px 0;">Complete Your Student Profile</h3>
<p style="color: #667085; font-size: 0.88rem; margin: 0;">Your Supabase Auth account is verified. Capture or upload a clear face photo to activate automated attendance.</p>
</div>""", unsafe_allow_html=True)

        meta = getattr(auth_user, "user_metadata", None) or {}
        new_name = st.text_input("Full Name", value=meta.get("full_name", ""), placeholder='e.g. Alex Morgan', key="student_onboard_name")

        cam_photo = st.camera_input("Optional: Capture Face Snapshot", key="student_onboard_cam")
        reg_photo = st.file_uploader("Or Upload Face Photo for Biometrics", type=['jpg', 'jpeg', 'png'], key="reg_photo_uploader")
        captured_img_np = np.array(Image.open(cam_photo)) if cam_photo else None

        st.markdown("<p style='font-size: 0.88rem; font-weight: 600; color: #172B4D; margin-top: 10px; margin-bottom: 4px;'>Optional: Voice Profile Enrollment</p>", unsafe_allow_html=True)
        audio_data = audio_input_or_upload('Record roll-call phrase (e.g. "I am present")', key="student_onboard_audio")

        st.write("")
        if st.button('Save Profile & Enter Student Portal', type='primary', use_container_width=True, key="student_onboard_save"):
            if not new_name.strip():
                st.warning('Please enter your full name.')
                return
            target_img_np = None
            if reg_photo is not None:
                target_img_np = np.array(Image.open(reg_photo))
            elif captured_img_np is not None:
                target_img_np = captured_img_np

            if target_img_np is None:
                st.warning("Please capture or upload a face photo for registration.")
                return

            with st.spinner('Analyzing facial vectors...'):
                from src.pipelines.face_pipeline import get_face_embeddings, train_classifier
                encodings = get_face_embeddings(target_img_np)
                if not encodings:
                    st.error("No distinct face detected. Please ensure clear lighting.")
                    return
                face_emb = encodings[0].tolist()
                voice_emb = None
                if audio_data:
                    from src.pipelines.voice_pipeline import get_voice_embedding
                    voice_emb = get_voice_embedding(audio_data.read())

                try:
                    profile = create_student_profile(
                        user_id=str(auth_user.id),
                        name=new_name,
                        face_embedding=face_emb,
                        voice_embedding=voice_emb,
                    )
                    if profile:
                        train_classifier()
                        st.session_state.is_logged_in = True
                        st.session_state.user_role = 'student'
                        st.session_state.student_data = profile
                        st.toast(f'Profile created! Welcome {new_name}.')
                        time.sleep(0.5)
                        st.rerun()
                except Exception as e:
                    st.error(f"Database error: {e}")


def student_auth_gate():
    c1, c2 = st.columns([3, 1], vertical_alignment='center')
    with c1:
        header_dashboard(page_title="Student Authentication")
    with c2:
        if st.button("← Home", type='secondary', key='loginbackbtn', use_container_width=True):
            st.session_state['login_type'] = None
            st.rerun()

    st.write("")
    if st.session_state.get("pending_join_code"):
        st.info(f"Sign in or create a student account to enroll in course **{st.session_state['pending_join_code']}**.")

    with st.container(border=True):
        checkin_header_html = """<div style="margin-bottom: 14px;">
<div style="display: inline-block; background: #EEF4FF; color: #2F6FED; border: 1px solid #CFE0FC; padding: 2px 8px; border-radius: 4px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; margin-bottom: 6px;">
Supabase Auth &bull; Student Access
</div>
<h2 style="font-size: 1.4rem; font-weight: 800; color: #172B4D; margin: 0 0 4px 0;">Student Sign In</h2>
<p style="color: #667085; font-size: 0.88rem; margin: 0;">Authenticate via Supabase Auth to access your courses, attendance analytics, and biometric profile.</p>
</div>"""
        st.markdown(checkin_header_html, unsafe_allow_html=True)

        if "student_auth_mode" not in st.session_state:
            st.session_state.student_auth_mode = "login"

        m1, m2 = st.columns(2)
        with m1:
            t1 = "primary" if st.session_state.student_auth_mode == "login" else "secondary"
            if st.button("Sign In", type=t1, use_container_width=True, key="student_tab_login"):
                st.session_state.student_auth_mode = "login"
                st.rerun()
        with m2:
            t2 = "primary" if st.session_state.student_auth_mode == "register" else "secondary"
            if st.button("Create Account", type=t2, use_container_width=True, key="student_tab_register"):
                st.session_state.student_auth_mode = "register"
                st.rerun()

        st.write("")
        if st.session_state.student_auth_mode == "login":
            std_email = st.text_input("Email", placeholder="e.g. student@university.edu", key="student_login_email")
            std_pass = st.text_input("Password", type="password", placeholder="Enter password", key="student_login_pass")
            if st.button("Sign In to Student Portal", type="primary", use_container_width=True, key="student_signin_submit"):
                if not std_email.strip() or not std_pass:
                    st.warning("Please enter both email and password.")
                else:
                    try:
                        sign_in_with_email(std_email, std_pass)
                        st.toast("Signed in!")
                        time.sleep(0.3)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Sign in failed: {e}")
        else:
            reg_name = st.text_input("Full Name", placeholder="e.g. Alex Morgan", key="student_reg_name")
            reg_email = st.text_input("Email", placeholder="e.g. student@university.edu", key="student_reg_email")
            reg_pass = st.text_input("Password", type="password", placeholder="Choose a password (min 6 chars)", key="student_reg_pass")
            reg_pass_confirm = st.text_input("Confirm Password", type="password", placeholder="Re-enter password", key="student_reg_pass_confirm")
            if st.button("Create Student Account", type="primary", use_container_width=True, key="student_signup_submit"):
                if not reg_name.strip() or not reg_email.strip() or not reg_pass:
                    st.warning("All fields are required.")
                elif len(reg_pass) < 6:
                    st.warning("Password must be at least 6 characters.")
                elif reg_pass != reg_pass_confirm:
                    st.error("Passwords do not match.")
                else:
                    try:
                        res = sign_up_with_email(
                            reg_email,
                            reg_pass,
                            metadata={"signup_role": "student", "full_name": reg_name.strip()},
                            email_redirect_to=get_auth_redirect_url("student"),
                        )
                        user = getattr(res, "user", None)
                        identities = getattr(user, "identities", None) if user else None
                        if getattr(res, "session", None):
                            st.success("Account created! Complete your biometric enrollment next.")
                            time.sleep(0.5)
                            st.rerun()
                        elif user and identities is not None and len(identities) == 0:
                            st.error("This email is already registered. Switch to **Sign In** and log in with your existing password.")
                        else:
                            st.success("Account created! Check your email to confirm (or disable 'Confirm email' in Supabase Auth -> Providers -> Email for instant signup).")
                    except Exception as e:
                        st.error(f"Registration failed: {e}")


def student_screen():
    style_page_background()
    style_base_layout()

    auth_user, student_profile = require_auth("student")
    if auth_user and student_profile:
        student_dashboard()
    elif auth_user:
        student_biometric_onboarding(auth_user)
    else:
        student_auth_gate()
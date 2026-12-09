import base64
import io
import urllib.parse
import segno
import streamlit as st
from src.utils.config import APP_LIVE_URL

_WHATSAPP_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#FFFFFF">'
    '<path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38'
    'c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91 0-2.65-1.03-5.14-2.9-7.01'
    'A9.82 9.82 0 0 0 12.04 2m5.75 14.07c-.24.68-1.41 1.3-1.95 1.38-.5.07-1.14.1-1.84-.12'
    '-.42-.14-.97-.32-1.67-.62-2.94-1.27-4.86-4.23-5.01-4.43-.15-.2-1.2-1.59-1.2-3.04'
    ' 0-1.45.76-2.16 1.03-2.46.27-.3.59-.37.78-.37h.56c.18 0 .42-.07.66.5.24.59.83 2.03'
    '.9 2.18.08.15.13.32.03.52-.1.2-.15.32-.3.5-.15.17-.31.39-.44.52-.15.15-.3.31-.13.61'
    '.17.3.77 1.27 1.65 2.06 1.13 1.01 2.09 1.32 2.39 1.47.3.15.47.12.64-.07.18-.2'
    '.74-.86.94-1.16.2-.3.4-.25.66-.15.27.1 1.7.8 1.99.95.3.15.49.22.56.34.08.13.08.73-.17 1.41z"/>'
    '</svg>'
)

_EMAIL_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="2" y="4" width="20" height="16" rx="2"/>'
    '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>'
    '</svg>'
)

_WA_LOGO_URI = "data:image/svg+xml;base64," + base64.b64encode(_WHATSAPP_SVG.encode("utf-8")).decode("ascii")
_EMAIL_LOGO_URI = "data:image/svg+xml;base64," + base64.b64encode(_EMAIL_SVG.encode("utf-8")).decode("ascii")


@st.dialog("Share Course")
def share_subject_dialog(subject_name, subject_code):
    join_url = f"{APP_LIVE_URL}/?join-code={subject_code}"

    # Generate crisp QR code
    qr = segno.make(join_url)
    out = io.BytesIO()
    qr.save(out, kind='png', scale=10, border=2, light='#FFFFFF', dark='#000000')
    qr_bytes = out.getvalue()
    qr_b64 = base64.b64encode(qr_bytes).decode("ascii")

    wa_msg = f"Join {subject_name} on SnapClass!\n\nCourse Code: {subject_code}\nClick to join directly: {join_url}"
    wa_url = f"https://wa.me/?text={urllib.parse.quote(wa_msg)}"

    email_sub = f"Course Enrollment: {subject_name} ({subject_code}) on SnapClass"
    email_body = (
        f"Hello,\n\nYou are invited to join {subject_name} on SnapClass.\n\n"
        f"Course Code: {subject_code}\nDirect Enrollment Link:\n{join_url}\n\nBest regards,\nSnapClass Platform"
    )
    email_url = f"mailto:?subject={urllib.parse.quote(email_sub)}&body={urllib.parse.quote(email_body)}"

    # Subject details banner
    banner_html = f"""<div style="background-color: #F7F6F2; padding: 12px 16px; border-radius: 8px; border: 1px solid #D9DEE7; margin-bottom: 1rem;">
<div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap;">
<span style="background-color: #172B4D; color: #FFFFFF; padding: 2px 8px; border-radius: 4px; font-weight: 700; font-size: 0.78rem; font-family: monospace;">
CODE: {subject_code}
</span>
</div>
<h3 style="color: #172B4D; margin: 0; font-size: 1.2rem; font-weight: 700;">{subject_name}</h3>
</div>"""
    st.markdown(banner_html, unsafe_allow_html=True)

    col1, col2 = st.columns([1.2, 1.0], gap="medium")

    with col1:
        st.markdown(
            "<p style='color: #172B4D; margin-bottom: 4px; font-size: 0.82rem; font-weight: 700; text-transform: uppercase;'>Enrollment Link</p>",
            unsafe_allow_html=True,
        )

        link_box_html = f"""<div style="background: #FFFFFF; border: 1px solid #D9DEE7; border-radius: 8px; padding: 8px 10px; margin-bottom: 12px; overflow-wrap: anywhere; word-break: break-word; font-family: monospace; font-size: 0.80rem; font-weight: 600; color: #2F6FED; user-select: all;">
{join_url}
</div>"""
        st.markdown(link_box_html, unsafe_allow_html=True)

        st.markdown(
            "<p style='color: #172B4D; margin-bottom: 6px; font-size: 0.82rem; font-weight: 700; text-transform: uppercase;'>Instant Dispatch</p>",
            unsafe_allow_html=True,
        )

        share_links_html = f"""<div style="display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px;">
<a class="snap-share-btn snap-share-wa" href="{wa_url}" target="_blank" rel="noopener noreferrer">
<img src="{_WA_LOGO_URI}" alt="WhatsApp" />
<span>Share via WhatsApp</span>
</a>
<a class="snap-share-btn snap-share-email" href="{email_url}" target="_blank" rel="noopener noreferrer">
<img src="{_EMAIL_LOGO_URI}" alt="Email" />
<span>Share via Email</span>
</a>
</div>"""
        st.markdown(share_links_html, unsafe_allow_html=True)

    with col2:
        st.markdown(
            "<p style='color: #172B4D; margin-bottom: 6px; font-size: 0.82rem; font-weight: 700; text-align: center; text-transform: uppercase;'>QR Code</p>",
            unsafe_allow_html=True,
        )
        qr_card_html = f"""<div class="snap-qr-card">
<img src="data:image/png;base64,{qr_b64}" alt="Course QR Code for {subject_code}" />
</div>"""
        st.markdown(qr_card_html, unsafe_allow_html=True)

        st.download_button(
            label="⬇️ Download QR",
            data=qr_bytes,
            file_name=f"SnapClass_QR_{subject_code}.png",
            mime="image/png",
            use_container_width=True,
            type="secondary",
        )

    info_html = f"""<div style="background-color: #F7F6F2; border: 1px solid #D9DEE7; border-left: 3px solid #172B4D; padding: 8px 12px; border-radius: 6px; margin-top: 8px; font-size: 0.80rem; color: #667085;">
Students scanning this QR code will be redirected directly to enroll in <strong>{subject_name}</strong>.
</div>"""
    st.markdown(info_html, unsafe_allow_html=True)

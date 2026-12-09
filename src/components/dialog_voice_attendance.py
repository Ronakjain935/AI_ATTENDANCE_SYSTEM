import streamlit as st
from src.database.config import supabase
import pandas as pd
from src.components.dialog_attendance_results import show_attendance_result
from datetime import datetime
from src.utils.compat import audio_input_or_upload

@st.dialog('Voice Attendance Verification')
def voice_attendance_dialog(selected_subject_id):
    st.markdown("""<div style="margin-bottom: 0.75rem;">
<div style="display: inline-block; background: #EEF4FF; color: #2F6FED; border: 1px solid #CFE0FC; padding: 2px 8px; border-radius: 4px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; margin-bottom: 4px;">
Acoustic Speaker AI
</div>
<p style="color: #667085; font-size: 0.88rem; margin: 0;">Record classroom roll-call audio. The speaker recognition engine identifies enrolled students by vocal embeddings.</p>
</div>""", unsafe_allow_html=True)

    audio_data = audio_input_or_upload("Record classroom roll-call audio")

    if st.button('🎙️ Analyze Voice Audio', use_container_width=True, type='primary'):
        if not audio_data:
            st.warning("Please record audio before analyzing.")
            return

        with st.spinner('Processing vocal embeddings...'):
            enrolled_res = supabase.table('subject_students').select("*, students(*)").eq('subject_id', selected_subject_id).execute()
            enrolled_students = enrolled_res.data

            if not enrolled_students:
                st.warning('No students enrolled in this course.')
                return
            candidates_dict = {
                s['students']['student_id']: s['students']['voice_embedding'] 
                for s in enrolled_students if s['students'].get('voice_embedding')
            }

            if not candidates_dict:
                st.error('No enrolled students have registered voice profiles.')
                return
            
            audio_bytes = audio_data.read()
            from src.pipelines.voice_pipeline import process_bulk_audio
            detected_scores = process_bulk_audio(audio_bytes, candidates_dict)

            results, attendance_to_log = [], []
            current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

            for node in enrolled_students:
                student = node['students']
                score = detected_scores.get(student['student_id'], 0.0)
                is_present = bool(score > 0)

                results.append({
                    "Name": student['name'],
                    "ID": student['student_id'],
                    "Confidence": f"{score:.2f}" if is_present else "-",
                    "Status": "Present" if is_present else "Absent"
                })

                attendance_to_log.append({
                    'student_id': student['student_id'],
                    'subject_id': selected_subject_id,
                    'timestamp': current_timestamp,
                    'is_present': bool(is_present)
                })
            st.session_state.voice_attendance_results = (pd.DataFrame(results), attendance_to_log)

    if st.session_state.get('voice_attendance_results'):
        st.divider()
        df_results, logs = st.session_state.voice_attendance_results
        show_attendance_result(df_results, logs)

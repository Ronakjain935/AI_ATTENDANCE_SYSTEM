-- Supabase Database Schema for SnapClass AI Attendance App (with Supabase Auth + RLS)
-- Safe to run on both fresh databases and existing SnapClass tables in Supabase SQL Editor.

-- 1. Teachers Table (linked to auth.users)
CREATE TABLE IF NOT EXISTS public.teachers (
    teacher_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
    username TEXT UNIQUE NOT NULL,
    password TEXT,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Ensure Auth columns exist when upgrading from an older schema
ALTER TABLE public.teachers
    ADD COLUMN IF NOT EXISTS user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE public.teachers
    ALTER COLUMN password DROP NOT NULL;

-- 2. Students Table (linked to auth.users)
CREATE TABLE IF NOT EXISTS public.students (
    student_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    face_embedding JSONB,
    voice_embedding JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE public.students
    ADD COLUMN IF NOT EXISTS user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE;

-- 3. Subjects Table
CREATE TABLE IF NOT EXISTS public.subjects (
    subject_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subject_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    section TEXT NOT NULL,
    teacher_id BIGINT NOT NULL REFERENCES public.teachers(teacher_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 4. Subject Students (Enrollments)
CREATE TABLE IF NOT EXISTS public.subject_students (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id BIGINT NOT NULL REFERENCES public.students(student_id) ON DELETE CASCADE,
    subject_id BIGINT NOT NULL REFERENCES public.subjects(subject_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(student_id, subject_id)
);

-- 5. Attendance Logs
CREATE TABLE IF NOT EXISTS public.attendance_logs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id BIGINT NOT NULL REFERENCES public.students(student_id) ON DELETE CASCADE,
    subject_id BIGINT NOT NULL REFERENCES public.subjects(subject_id) ON DELETE CASCADE,
    timestamp TEXT NOT NULL,
    is_present BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for RLS & foreign-key lookups
CREATE INDEX IF NOT EXISTS teachers_user_id_idx ON public.teachers (user_id);
CREATE INDEX IF NOT EXISTS students_user_id_idx ON public.students (user_id);
CREATE INDEX IF NOT EXISTS subjects_teacher_id_idx ON public.subjects (teacher_id);
CREATE INDEX IF NOT EXISTS subject_students_student_id_idx ON public.subject_students (student_id);
CREATE INDEX IF NOT EXISTS subject_students_subject_id_idx ON public.subject_students (subject_id);
CREATE INDEX IF NOT EXISTS attendance_logs_student_id_idx ON public.attendance_logs (student_id);
CREATE INDEX IF NOT EXISTS attendance_logs_subject_id_idx ON public.attendance_logs (subject_id);

-- Enable Row Level Security on all public tables
ALTER TABLE public.teachers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.students ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subjects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subject_students ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.attendance_logs ENABLE ROW LEVEL SECURITY;

-- Teachers RLS Policies
DROP POLICY IF EXISTS "teachers_select_own" ON public.teachers;
CREATE POLICY "teachers_select_own" ON public.teachers
    FOR SELECT TO authenticated
    USING (user_id = (select auth.uid()));

DROP POLICY IF EXISTS "teachers_insert_own" ON public.teachers;
CREATE POLICY "teachers_insert_own" ON public.teachers
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (select auth.uid()));

DROP POLICY IF EXISTS "teachers_update_own" ON public.teachers;
CREATE POLICY "teachers_update_own" ON public.teachers
    FOR UPDATE TO authenticated
    USING (user_id = (select auth.uid()))
    WITH CHECK (user_id = (select auth.uid()));

-- Students RLS Policies
DROP POLICY IF EXISTS "students_select_own_or_teacher" ON public.students;
CREATE POLICY "students_select_own_or_teacher" ON public.students
    FOR SELECT TO authenticated
    USING (
        user_id = (select auth.uid())
        OR EXISTS (
            SELECT 1 FROM public.teachers t
            WHERE t.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "students_insert_own" ON public.students;
CREATE POLICY "students_insert_own" ON public.students
    FOR INSERT TO authenticated
    WITH CHECK (user_id = (select auth.uid()));

DROP POLICY IF EXISTS "students_update_own" ON public.students;
CREATE POLICY "students_update_own" ON public.students
    FOR UPDATE TO authenticated
    USING (user_id = (select auth.uid()))
    WITH CHECK (user_id = (select auth.uid()));

-- Subjects RLS Policies
DROP POLICY IF EXISTS "subjects_select_authenticated" ON public.subjects;
CREATE POLICY "subjects_select_authenticated" ON public.subjects
    FOR SELECT TO authenticated
    USING (true);

DROP POLICY IF EXISTS "subjects_insert_teacher_own" ON public.subjects;
CREATE POLICY "subjects_insert_teacher_own" ON public.subjects
    FOR INSERT TO authenticated
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.teachers t
            WHERE t.teacher_id = subjects.teacher_id
              AND t.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "subjects_update_teacher_own" ON public.subjects;
CREATE POLICY "subjects_update_teacher_own" ON public.subjects
    FOR UPDATE TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.teachers t
            WHERE t.teacher_id = subjects.teacher_id
              AND t.user_id = (select auth.uid())
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.teachers t
            WHERE t.teacher_id = subjects.teacher_id
              AND t.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "subjects_delete_teacher_own" ON public.subjects;
CREATE POLICY "subjects_delete_teacher_own" ON public.subjects
    FOR DELETE TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.teachers t
            WHERE t.teacher_id = subjects.teacher_id
              AND t.user_id = (select auth.uid())
        )
    );

-- Subject Students (Enrollments) RLS Policies
DROP POLICY IF EXISTS "subject_students_select_member_or_teacher" ON public.subject_students;
CREATE POLICY "subject_students_select_member_or_teacher" ON public.subject_students
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.students st
            WHERE st.student_id = subject_students.student_id
              AND st.user_id = (select auth.uid())
        )
        OR EXISTS (
            SELECT 1 FROM public.subjects sub
            JOIN public.teachers t ON t.teacher_id = sub.teacher_id
            WHERE sub.subject_id = subject_students.subject_id
              AND t.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "subject_students_insert_own_student" ON public.subject_students;
CREATE POLICY "subject_students_insert_own_student" ON public.subject_students
    FOR INSERT TO authenticated
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.students st
            WHERE st.student_id = subject_students.student_id
              AND st.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "subject_students_delete_own_or_teacher" ON public.subject_students;
CREATE POLICY "subject_students_delete_own_or_teacher" ON public.subject_students
    FOR DELETE TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.students st
            WHERE st.student_id = subject_students.student_id
              AND st.user_id = (select auth.uid())
        )
        OR EXISTS (
            SELECT 1 FROM public.subjects sub
            JOIN public.teachers t ON t.teacher_id = sub.teacher_id
            WHERE sub.subject_id = subject_students.subject_id
              AND t.user_id = (select auth.uid())
        )
    );

-- Attendance Logs RLS Policies
DROP POLICY IF EXISTS "attendance_logs_select_own_or_teacher" ON public.attendance_logs;
CREATE POLICY "attendance_logs_select_own_or_teacher" ON public.attendance_logs
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.students st
            WHERE st.student_id = attendance_logs.student_id
              AND st.user_id = (select auth.uid())
        )
        OR EXISTS (
            SELECT 1 FROM public.subjects sub
            JOIN public.teachers t ON t.teacher_id = sub.teacher_id
            WHERE sub.subject_id = attendance_logs.subject_id
              AND t.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "attendance_logs_insert_teacher_own" ON public.attendance_logs;
CREATE POLICY "attendance_logs_insert_teacher_own" ON public.attendance_logs
    FOR INSERT TO authenticated
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.subjects sub
            JOIN public.teachers t ON t.teacher_id = sub.teacher_id
            WHERE sub.subject_id = attendance_logs.subject_id
              AND t.user_id = (select auth.uid())
        )
    );

DROP POLICY IF EXISTS "attendance_logs_delete_teacher_own" ON public.attendance_logs;
CREATE POLICY "attendance_logs_delete_teacher_own" ON public.attendance_logs
    FOR DELETE TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.subjects sub
            JOIN public.teachers t ON t.teacher_id = sub.teacher_id
            WHERE sub.subject_id = attendance_logs.subject_id
              AND t.user_id = (select auth.uid())
        )
    );

-- Reload PostgREST Schema Cache
NOTIFY pgrst, 'reload schema';

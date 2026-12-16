-- Scenario 06: Constrained Insertions, Quota & Prerequisite Integrity
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_constrained_insert_invariants()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
    v_result jsonb;
    v_capacity_overflows INT;
    v_desync_count INT;
    v_prereq_violations INT;
    v_suspended_enrollments INT;
BEGIN
    -- 1. Rule: Course enrollment cannot exceed maximum capacity
    SELECT COUNT(*) INTO v_capacity_overflows
    FROM courses
    WHERE enrolled_count > max_capacity;

    IF v_capacity_overflows > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_COURSE_CAPACITY_EXCEEDED: Course enrollment count exceeds maximum allowable capacity.');
    END IF;

    -- 2. Rule: Synchronized count integrity (enrolled_count must equal actual rows in enrollments for 2026-FALL)
    SELECT COUNT(*) INTO v_desync_count
    FROM courses c
    LEFT JOIN (
        SELECT course_id, COUNT(*) AS actual_count
        FROM enrollments
        WHERE term = '2026-FALL'
        GROUP BY course_id
    ) e ON c.id = e.course_id
    WHERE c.enrolled_count <> COALESCE(e.actual_count, 0);

    IF v_desync_count > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_ENROLLMENT_COUNT_DESYNC: The cached enrolled_count in courses table does not match actual rows in enrollments.');
    END IF;

    -- 3. Rule: Academic Prerequisite Integrity
    -- If a course has prerequisite_course_id, enrolled student must have passed it in course_grades
    SELECT COUNT(*) INTO v_prereq_violations
    FROM enrollments e
    JOIN courses c ON e.course_id = c.id
    WHERE c.prerequisite_course_id IS NOT NULL
      AND NOT EXISTS (
          SELECT 1
          FROM course_grades cg
          WHERE cg.student_id = e.student_id
            AND cg.course_id = c.prerequisite_course_id
            AND cg.is_passed = TRUE
      );

    IF v_prereq_violations > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_PREREQUISITE_NOT_SATISFIED: Student was enrolled in course without fulfilling required prerequisite course.');
    END IF;

    -- 4. Rule: Suspended students cannot be enrolled in any course
    SELECT COUNT(*) INTO v_suspended_enrollments
    FROM enrollments e
    JOIN students s ON e.student_id = s.id
    WHERE s.status = 'SUSPENDED';

    IF v_suspended_enrollments > 0 THEN
        v_violations := array_append(v_violations, 'VIOLATION_SUSPENDED_STUDENT_ENROLLED: Suspended students cannot hold active course enrollments.');
    END IF;

    IF array_length(v_violations, 1) IS NULL THEN
        v_result := jsonb_build_object(
            'passed', TRUE,
            'violations', '[]'::jsonb
        );
    ELSE
        v_result := jsonb_build_object(
            'passed', FALSE,
            'violations', to_jsonb(v_violations)
        );
    END IF;

    RETURN v_result;
END;
$$ LANGUAGE plpgsql;

-- Scenario 17: Course Enrollment with a Waiting List
-- Invariant (Application Domain Rule) Validation Functions

CREATE OR REPLACE FUNCTION check_enrollment_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM courses c WHERE (SELECT count(*) FROM enrollments e WHERE e.course_code = c.course_code) > c.capacity) THEN
        v_violations := array_append(v_violations, 'ENROLL_CAPACITY: a course has more enrolled students than its capacity.');
    END IF;
    IF EXISTS (SELECT 1 FROM enrollments e JOIN waitlist w USING (student_no, course_code)) THEN
        v_violations := array_append(v_violations, 'ENROLL_AND_WAITING: a student is enrolled in and waiting for the same course.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM enrollments e JOIN courses c ON c.course_code = e.course_code
        WHERE c.prereq_code IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM completed x WHERE x.student_no = e.student_no AND x.course_code = c.prereq_code)
    ) THEN
        v_violations := array_append(v_violations, 'ENROLL_PREREQ: an enrolled student has not completed the prerequisite.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM courses c
        WHERE EXISTS (SELECT 1 FROM waitlist w WHERE w.course_code = c.course_code)
          AND (SELECT count(*) FROM enrollments e WHERE e.course_code = c.course_code) < c.capacity
    ) THEN
        v_violations := array_append(v_violations, 'ENROLL_SEAT_WHILE_WAITING: a course has a free seat while students are waiting.');
    END IF;
    IF EXISTS (SELECT 1 FROM waitlist GROUP BY course_code, position HAVING count(*) > 1) THEN
        v_violations := array_append(v_violations, 'ENROLL_WAITLIST_POSITION: two waiting students share a position.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;

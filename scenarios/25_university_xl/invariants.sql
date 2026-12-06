-- Scenario 25: University Course Registration with Waiting Lists (large data set)
-- Invariant (Application Domain Rule) Validation Functions. As in 06_constrained_insert and 17_course_waitlist, the
-- registration rules live in the application: capacity is counted from the enrollment rows, there is no UNIQUE
-- constraint against a double enrollment, and waiting-list positions and registration numbers are application values.

CREATE OR REPLACE FUNCTION check_university_xl_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (
        SELECT 1 FROM sections x
        WHERE (SELECT count(*) FROM enrollments e
               WHERE e.section_id = x.section_id AND e.status IN ('ENROLLED', 'COMPLETED')) > x.capacity
    ) THEN
        v_violations := array_append(v_violations, 'UX_SECTION_OVER_CAPACITY: a section has more students than its capacity.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM sections x JOIN rooms r ON r.room_code = x.room_code
        WHERE x.status = 'OPEN' AND x.capacity > r.seats
    ) THEN
        v_violations := array_append(v_violations, 'UX_ROOM_SEATS: a section''s capacity exceeds the seats of its room.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM sections WHERE status = 'OPEN'
        GROUP BY term_code, room_code, slot_code HAVING count(*) > 1
    ) THEN
        v_violations := array_append(v_violations, 'UX_ROOM_CLASH: two open sections use the same room in the same time slot.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM enrollments e JOIN sections x ON x.section_id = e.section_id
        WHERE e.status = 'ENROLLED'
        GROUP BY e.student_id, x.term_code, x.course_code HAVING count(*) > 1
    ) THEN
        v_violations := array_append(v_violations, 'UX_DOUBLE_ENROLLMENT: a student is enrolled twice in the same course in one term.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM enrollments e JOIN sections x ON x.section_id = e.section_id
        WHERE e.status = 'ENROLLED'
        GROUP BY e.student_id, x.term_code, x.slot_code HAVING count(*) > 1
    ) THEN
        v_violations := array_append(v_violations, 'UX_TIME_CLASH: a student is enrolled in two sections in the same time slot.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM enrollments e JOIN sections x ON x.section_id = e.section_id
        JOIN courses c ON c.course_code = x.course_code
        WHERE e.status = 'ENROLLED'
        GROUP BY e.student_id, x.term_code HAVING sum(c.credits) > 18
    ) THEN
        v_violations := array_append(v_violations, 'UX_CREDIT_LIMIT: a student carries more than 18 credits in a term.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM waitlist GROUP BY section_id
        HAVING min(position) <> 1 OR max(position) <> count(*) OR count(DISTINCT position) <> count(*)
    ) THEN
        v_violations := array_append(v_violations, 'UX_WAITLIST_POSITIONS: the positions of a waiting list are not 1, 2, ..., n.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM sections x
        WHERE (SELECT count(*) FROM waitlist w WHERE w.section_id = x.section_id) > x.waitlist_cap
    ) THEN
        v_violations := array_append(v_violations, 'UX_WAITLIST_CAP: a waiting list is longer than allowed.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM waitlist w JOIN sections x ON x.section_id = w.section_id
        WHERE EXISTS (SELECT 1 FROM enrollments e JOIN sections y ON y.section_id = e.section_id
                      WHERE e.student_id = w.student_id AND e.status = 'ENROLLED'
                        AND y.term_code = x.term_code AND y.course_code = x.course_code)
    ) OR EXISTS (
        SELECT 1 FROM waitlist w JOIN sections x ON x.section_id = w.section_id
        GROUP BY w.student_id, x.term_code, x.course_code HAVING count(*) > 1
    ) THEN
        v_violations := array_append(v_violations, 'UX_WAITING_AND_ENROLLED: a student waits for a course twice or for a course he is enrolled in.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM sections x
        WHERE x.status = 'CANCELLED'
          AND (EXISTS (SELECT 1 FROM enrollments e WHERE e.section_id = x.section_id AND e.status = 'ENROLLED')
               OR EXISTS (SELECT 1 FROM waitlist w WHERE w.section_id = x.section_id))
    ) THEN
        v_violations := array_append(v_violations, 'UX_CANCELLED_SECTION_ACTIVE: a cancelled section still has enrolled or waiting students.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM students s
        WHERE s.status = 'WITHDRAWN'
          AND (EXISTS (SELECT 1 FROM enrollments e WHERE e.student_id = s.student_id AND e.status = 'ENROLLED')
               OR EXISTS (SELECT 1 FROM waitlist w WHERE w.student_id = s.student_id))
    ) THEN
        v_violations := array_append(v_violations, 'UX_WITHDRAWN_ACTIVE: a withdrawn student is still enrolled or waiting.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM students s
        LEFT JOIN (SELECT student_id, sum(amount) AS total FROM fee_ledger GROUP BY student_id) f
               ON f.student_id = s.student_id
        WHERE s.balance <> COALESCE(f.total, 0)
    ) THEN
        v_violations := array_append(v_violations, 'UX_BALANCE_LEDGER: a student balance differs from the fee ledger.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM students s
        LEFT JOIN (SELECT e.student_id, round(sum(g.points * c.credits) / sum(c.credits), 2) AS gpa
                   FROM enrollments e JOIN sections x ON x.section_id = e.section_id
                   JOIN courses c ON c.course_code = x.course_code JOIN grade_scale g ON g.grade = e.grade
                   WHERE e.status = 'COMPLETED' GROUP BY e.student_id) r ON r.student_id = s.student_id
        WHERE s.gpa IS DISTINCT FROM r.gpa
    ) THEN
        v_violations := array_append(v_violations, 'UX_GPA: a student''s GPA differs from the completed grades.');
    END IF;
    IF EXISTS (SELECT 1 FROM enrollments WHERE (status = 'COMPLETED') <> (grade IS NOT NULL))
       OR EXISTS (
        SELECT 1 FROM (SELECT DISTINCT ON (enrollment_id) enrollment_id, new_grade FROM grade_changes
                       ORDER BY enrollment_id, change_id DESC) h
        JOIN enrollments e ON e.enrollment_id = h.enrollment_id
        WHERE e.grade IS DISTINCT FROM h.new_grade
    ) THEN
        v_violations := array_append(v_violations, 'UX_GRADE_HISTORY: a grade differs from its last grade change, or a grade is set on an enrollment that is not completed.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM enrollments e JOIN sections x ON x.section_id = e.section_id
        GROUP BY x.term_code, e.reg_no HAVING count(*) > 1
    ) OR EXISTS (
        SELECT 1 FROM enrollments e JOIN sections x ON x.section_id = e.section_id
        JOIN terms t ON t.term_code = x.term_code
        WHERE e.reg_no < 1 OR e.reg_no >= t.next_reg_no
    ) THEN
        v_violations := array_append(v_violations, 'UX_REG_NO: registration numbers of a term are not unique or not below the term''s next number.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;

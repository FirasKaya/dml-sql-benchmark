-- Scenario 22: Hospital Rostering and On-Call Scheduling (large data set)
-- Invariant (Application Domain Rule) Validation Functions. Staffing bounds, the senior rule, the rest rule and the
-- weekly limit span several rows, so no table constraint can enforce them (the write-skew example of Kleppmann 2017,
-- ch. 7, and Cahill et al. 2008).

CREATE OR REPLACE FUNCTION check_hospital_xl_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (
        SELECT 1 FROM shifts s
        LEFT JOIN (SELECT shift_id, count(*) AS n FROM assignments GROUP BY shift_id) c ON c.shift_id = s.shift_id
        WHERE COALESCE(c.n, 0) < s.min_staff
    ) THEN
        v_violations := array_append(v_violations, 'HX_MIN_STAFF: a shift has fewer doctors than min_staff.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM shifts s
        JOIN (SELECT shift_id, count(*) AS n FROM assignments GROUP BY shift_id) c ON c.shift_id = s.shift_id
        WHERE c.n > s.max_staff
    ) THEN
        v_violations := array_append(v_violations, 'HX_MAX_STAFF: a shift has more doctors than max_staff.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM shifts s
        WHERE s.needs_senior
          AND NOT EXISTS (SELECT 1 FROM assignments a JOIN doctors d ON d.doctor_id = a.doctor_id
                          WHERE a.shift_id = s.shift_id AND d.grade IN ('SPECIALIST', 'CONSULTANT'))
    ) THEN
        v_violations := array_append(v_violations, 'HX_SENIOR: a shift that needs a senior doctor has none.');
    END IF;
    IF EXISTS (SELECT 1 FROM assignments GROUP BY shift_id, doctor_id HAVING count(*) > 1) THEN
        v_violations := array_append(v_violations, 'HX_DOUBLE: a doctor is assigned twice to the same shift.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM assignments a JOIN doctors d ON d.doctor_id = a.doctor_id JOIN shifts s ON s.shift_id = a.shift_id
        WHERE d.dept_code <> s.dept_code
    ) THEN
        v_violations := array_append(v_violations, 'HX_DEPARTMENT: a doctor works a shift of another department.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM assignments a JOIN shifts s ON s.shift_id = a.shift_id
        WHERE s.required_qual IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM doctor_qualifications q
                          WHERE q.doctor_id = a.doctor_id AND q.qual_code = s.required_qual
                            AND q.valid_until >= s.shift_date)
    ) THEN
        v_violations := array_append(v_violations, 'HX_QUALIFICATION: a doctor works a shift without the required valid qualification.');
    END IF;
    IF EXISTS (
        SELECT 1
        FROM assignments a1 JOIN shifts s1 ON s1.shift_id = a1.shift_id
        JOIN assignments a2 ON a2.doctor_id = a1.doctor_id AND a2.assignment_id > a1.assignment_id
        JOIN shifts s2 ON s2.shift_id = a2.shift_id
        WHERE s2.shift_date BETWEEN s1.shift_date - 1 AND s1.shift_date + 1
          AND s1.starts_at < s2.ends_at + interval '11 hours' AND s2.starts_at < s1.ends_at + interval '11 hours'
    ) THEN
        v_violations := array_append(v_violations, 'HX_REST: a doctor has two shifts less than 11 hours apart.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM assignments a JOIN shifts s ON s.shift_id = a.shift_id JOIN doctors d ON d.doctor_id = a.doctor_id
        GROUP BY a.doctor_id, s.week_no, d.weekly_limit
        HAVING count(*) > d.weekly_limit
    ) THEN
        v_violations := array_append(v_violations, 'HX_WEEKLY_LIMIT: a doctor has more shifts in a week than weekly_limit.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM assignments a JOIN shifts s ON s.shift_id = a.shift_id
        JOIN leave_requests l ON l.doctor_id = a.doctor_id AND l.status = 'APPROVED'
        WHERE s.shift_date BETWEEN l.first_day AND l.last_day
    ) THEN
        v_violations := array_append(v_violations, 'HX_LEAVE_CLASH: a doctor works a shift during approved leave.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM assignments a JOIN doctors d ON d.doctor_id = a.doctor_id JOIN shifts s ON s.shift_id = a.shift_id
        JOIN roster_weeks w ON w.week_no = s.week_no
        WHERE d.status = 'SUSPENDED' AND NOT w.is_closed
    ) THEN
        v_violations := array_append(v_violations, 'HX_SUSPENDED: a suspended doctor is assigned to a shift of an open week.');
    END IF;
    IF EXISTS (
        SELECT 1
        FROM (SELECT shift_id, doctor_id, sum(CASE action WHEN 'ON' THEN 1 ELSE -1 END) AS n
              FROM assignment_history GROUP BY shift_id, doctor_id) h
        FULL JOIN (SELECT shift_id, doctor_id, count(*) AS n FROM assignments GROUP BY shift_id, doctor_id) a
               ON a.shift_id = h.shift_id AND a.doctor_id = h.doctor_id
        WHERE COALESCE(h.n, 0) <> COALESCE(a.n, 0)
    ) THEN
        v_violations := array_append(v_violations, 'HX_HISTORY: the assignment history does not match the assignments.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM doctors d
        LEFT JOIN (SELECT doctor_id, sum(delta) AS s FROM leave_events GROUP BY doctor_id) e ON e.doctor_id = d.doctor_id
        WHERE d.leave_days_left <> COALESCE(e.s, 0) OR d.leave_days_left < 0
    ) OR EXISTS (
        SELECT 1 FROM leave_requests WHERE days <> last_day - first_day + 1 OR last_day < first_day
    ) THEN
        v_violations := array_append(v_violations, 'HX_LEAVE_LEDGER: leave days are negative or differ from the leave events.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM overtime_accounts o
        LEFT JOIN (SELECT doctor_id, sum(hours) AS h, sum(amount) AS m FROM overtime_entries GROUP BY doctor_id) e
               ON e.doctor_id = o.doctor_id
        WHERE o.hours_due <> COALESCE(e.h, 0) OR o.amount_due <> COALESCE(e.m, 0)
    ) OR EXISTS (
        SELECT 1 FROM overtime_entries e WHERE NOT EXISTS (SELECT 1 FROM overtime_accounts o WHERE o.doctor_id = e.doctor_id)
    ) THEN
        v_violations := array_append(v_violations, 'HX_OVERTIME_LEDGER: an overtime account differs from its entries.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM (
            SELECT requester_shift_id AS shift_id, requester_id AS doctor_id FROM swap_requests WHERE status = 'PENDING'
            UNION ALL
            SELECT partner_shift_id, partner_id FROM swap_requests WHERE status = 'PENDING'
        ) p GROUP BY shift_id, doctor_id HAVING count(*) > 1
    ) THEN
        v_violations := array_append(v_violations, 'HX_SWAP_DUPLICATE: an assignment is part of two pending swap requests.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM swap_requests r JOIN shifts s ON s.shift_id IN (r.requester_shift_id, r.partner_shift_id)
        JOIN roster_weeks w ON w.week_no = s.week_no
        WHERE r.status = 'PENDING' AND w.is_closed
    ) OR EXISTS (
        SELECT 1 FROM leave_requests l JOIN roster_weeks w ON l.first_day <= w.monday + 6 AND l.last_day >= w.monday
        WHERE l.status = 'PENDING' AND w.is_closed
    ) THEN
        v_violations := array_append(v_violations, 'HX_CLOSED_PENDING: a pending swap or leave request touches a closed week.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM roster_weeks w
        WHERE (w.is_closed AND EXISTS (SELECT 1 FROM roster_weeks x WHERE x.week_no < w.week_no AND NOT x.is_closed))
           OR (w.ot_paid AND NOT w.is_closed)
    ) THEN
        v_violations := array_append(v_violations, 'HX_WEEK_ORDER: weeks are closed out of order or paid before closing.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;

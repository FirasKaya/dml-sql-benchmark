-- Alternative state: a new, empty section DS330-04 uses the annex KANX at MWF-13, so no other section can move there.
INSERT INTO sections (section_id, term_code, course_code, section_no, slot_code, room_code, capacity, waitlist_cap, status)
SELECT max(section_id) + 1, '2026-FA', 'DS330', '04', 'MWF-13', 'KANX', 40, 5, 'OPEN' FROM sections;

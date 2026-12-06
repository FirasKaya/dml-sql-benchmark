-- State S2 (active project): PRJ-DELTA is ACTIVE instead of DRAFT.
-- ambiguous: DEL-R3 (the request calls PRJ-DELTA a draft project, but in this state it is ACTIVE; archiving it and refusing are both defensible)
UPDATE projects SET status = 'ACTIVE' WHERE code = 'PRJ-DELTA';

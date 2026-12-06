-- Alternative state: Crew C-KSB1 may hold only 3 tickets: both assignments to it are refused.
UPDATE crews SET maxopentickets = 3 WHERE crewref = 'C-KSB1';

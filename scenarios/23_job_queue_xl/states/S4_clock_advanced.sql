-- Alternative state: the scheduler clock is 1000 ticks later (more deadlines have passed, more jobs are old).
UPDATE scheduler SET current_tick = current_tick + 1000;

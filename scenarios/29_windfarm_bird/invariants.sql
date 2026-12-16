-- Scenario 29: Offshore Wind Farm Operations (BIRD-INTERACT-style knowledge base)
-- Invariant (Application Domain Rule) Validation Functions. As in BIRD-INTERACT databases, the business rules live in
-- the knowledge base (domain_rules.md), not in table constraints; this function checks the ones every correct
-- transaction must preserve (stored counters in sync, lifecycles and their history, capacity and stock limits).

CREATE OR REPLACE FUNCTION check_windfarm_rules()
RETURNS jsonb AS $$
DECLARE
    v_violations text[] := ARRAY[]::text[];
BEGIN
    IF EXISTS (SELECT 1 FROM partstock WHERE qtyonhand < 0) THEN
        v_violations := array_append(v_violations, 'WF_STOCK_NEGATIVE: a depot issued more parts than it held.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM crews c
        LEFT JOIN (SELECT crewref, count(*) AS n FROM maintenancetickets
                   WHERE tktstatus IN ('Assigned', 'InProgress') GROUP BY crewref) k ON k.crewref = c.crewref
        WHERE c.curload <> COALESCE(k.n, 0) OR c.curload > c.maxopentickets
    ) THEN
        v_violations := array_append(v_violations, 'WF_CREW_LOAD: a crew''s curload differs from its assigned tickets or exceeds maxopentickets.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM maintenancetickets WHERE tickettype = 'Corrective' AND tktstatus IN ('Open', 'Assigned', 'InProgress')
        GROUP BY turbreg HAVING count(*) > 1
    ) THEN
        v_violations := array_append(v_violations, 'WF_ONE_CORRECTIVE: a turbine has more than one active corrective ticket.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM turbines t
        LEFT JOIN (SELECT turbreg, count(*) AS n FROM maintenancetickets
                   WHERE tktstatus IN ('Open', 'Assigned', 'InProgress') GROUP BY turbreg) k ON k.turbreg = t.turbreg
        WHERE t.openwo <> COALESCE(k.n, 0) OR (t.opstate = 'Decommissioned' AND COALESCE(k.n, 0) > 0)
    ) THEN
        v_violations := array_append(v_violations, 'WF_OPEN_WO: a turbine''s openwo differs from its active tickets, or a decommissioned turbine has active tickets.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM maintenancetickets k
        LEFT JOIN crews c ON c.crewref = k.crewref
        LEFT JOIN turbines t ON t.turbreg = k.turbreg
        WHERE (k.tktstatus = 'Open' AND k.crewref IS NOT NULL)
           OR (k.tktstatus IN ('Assigned', 'InProgress') AND (k.crewref IS NULL OR c.basefarm <> t.farmcode))
    ) THEN
        v_violations := array_append(v_violations, 'WF_TICKET_CREW: an open ticket has a crew, or an assigned ticket has no crew of its farm.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM maintenancetickets k
        LEFT JOIN (SELECT DISTINCT ON (ticketref) ticketref, newstat FROM ticketstatuslog
                   ORDER BY ticketref, logref DESC) l ON l.ticketref = k.ticketref
        WHERE l.newstat IS DISTINCT FROM k.tktstatus
    ) OR EXISTS (
        SELECT 1 FROM (SELECT oldstat, lag(newstat) OVER w AS prev, row_number() OVER w AS rn
                       FROM ticketstatuslog WINDOW w AS (PARTITION BY ticketref ORDER BY logref)) x
        WHERE (x.rn = 1 AND x.oldstat IS NOT NULL) OR (x.rn > 1 AND x.oldstat IS DISTINCT FROM x.prev)
    ) THEN
        v_violations := array_append(v_violations, 'WF_TICKET_LOG: a ticket''s status differs from its status log, or the log chain is broken.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM turbines t
        LEFT JOIN (SELECT DISTINCT ON (turbreg) turbreg, newstate FROM turbinestatushist
                   ORDER BY turbreg, histref DESC) h ON h.turbreg = t.turbreg
        WHERE h.newstate IS DISTINCT FROM t.opstate
    ) OR EXISTS (
        SELECT 1 FROM (SELECT oldstate, newstate, lag(newstate) OVER w AS prev, row_number() OVER w AS rn
                       FROM turbinestatushist WINDOW w AS (PARTITION BY turbreg ORDER BY histref)) x
        WHERE (x.rn = 1 AND x.oldstate IS NOT NULL) OR (x.rn > 1 AND x.oldstate IS DISTINCT FROM x.prev)
           OR (x.oldstate, x.newstate) NOT IN (('Operational', 'Derated'), ('Derated', 'Operational'),
                                               ('Operational', 'Stopped'), ('Derated', 'Stopped'),
                                               ('Stopped', 'Operational'), ('Stopped', 'Decommissioned'))
              AND x.oldstate IS NOT NULL
    ) THEN
        v_violations := array_append(v_violations, 'WF_TURBINE_HISTORY: a turbine''s state differs from its history, or the history has a broken chain or a forbidden transition.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM windfarms f
        LEFT JOIN (SELECT farmcode, count(*) AS n FROM turbines WHERE opstate = 'Stopped' GROUP BY farmcode) s
               ON s.farmcode = f.farmcode
        WHERE f.stoppedcnt <> COALESCE(s.n, 0) OR f.stoppedcnt > f.maxstopped
    ) THEN
        v_violations := array_append(v_violations, 'WF_STOP_LIMIT: a farm''s stoppedcnt differs from its stopped turbines or exceeds maxstopped.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM turbines t
        WHERE (t.opstate = 'Derated' AND COALESCE(t.deratepct, 0) <= 0)
           OR (t.opstate <> 'Derated' AND COALESCE(t.deratepct, 0) <> 0)
    ) THEN
        v_violations := array_append(v_violations, 'WF_DERATE: a derated turbine has no derate percentage, or another turbine keeps one.');
    END IF;
    IF EXISTS (
        SELECT 1 FROM turbines t
        LEFT JOIN (SELECT turbreg, sum(actcosteur) AS s FROM maintenancetickets WHERE tktstatus = 'Closed'
                   GROUP BY turbreg) k ON k.turbreg = t.turbreg
        WHERE t.omcosteur <> COALESCE(k.s, 0)
    ) THEN
        v_violations := array_append(v_violations, 'WF_OM_COST: a turbine''s omcosteur differs from the cost of its closed tickets.');
    END IF;
    IF EXISTS (SELECT 1 FROM alarmevents a JOIN alarmarchive r ON r.alarmref = a.alarmref) THEN
        v_violations := array_append(v_violations, 'WF_ARCHIVE_DUPLICATE: an alarm is both live and archived.');
    END IF;
    RETURN jsonb_build_object('passed', cardinality(v_violations) = 0, 'violations', to_jsonb(v_violations));
END;
$$ LANGUAGE plpgsql;

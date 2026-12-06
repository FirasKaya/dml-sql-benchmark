Knowledge base (offshore wind farm operations). Requests use the names below; apply each definition exactly as written.

Conventions (apply to every definition)
- C-1 Reporting Date: every rule is evaluated as of 2026-06-30 (never use the system clock); new rows dated "today" get DATE '2026-06-30'.
- C-2 Recent Window: readts / measts on or after '2026-06-01 00:00' (up to the Reporting Date).
- C-3 Text matching: values written by a request use exactly the canonical spelling given here. When a definition says "in any letter case", compare with lower(trim(value)).

Performance
- KB-1 Valid SCADA Reading: a scadareadings row with windspdms and activepwrkw both present and a qcflag that is not 'suspect' in any letter case. A missing qcflag means "not screened yet" and the reading counts as valid.
- KB-2 Effective Rated Power (ERP, kW): ERP = Base Rating x (1 - deratepct / 100), where Base Rating is the turbine's own ratedkw, or its model's ratedkw when the turbine's is missing; a missing deratepct counts as 0.
- KB-3 Capacity Factor (CF): CF = (average activepwrkw over the turbine's Valid SCADA Readings) / ERP. Negative power (self-consumption) is included. A turbine with fewer than 30 Valid SCADA Readings has no CF.
- KB-4 Underperforming Turbine: a turbine whose CF is below 0.30 (a turbine without a CF is never underperforming).
- KB-5 Wake Loss Index (WLI) of a farm: WLI = 1 - avg CF(turbines with wakegrp 'Rear') / avg CF(turbines with wakegrp 'Front'), over the farm's turbines that have a CF and are not 'Decommissioned'. Expressed as a fraction (0.12 = 12 %).

Drivetrain condition
- KB-6 Geared Turbine: a turbine whose model's gearboxtype is 'geared' in any letter case. Every other gearbox type is direct-drive: such turbines have no gearbox and their gearoiltempc channel carries a placeholder value that must be ignored.
- KB-7 Gearbox Overheat Condition (GOC): a Geared Turbine with at least 5 Valid SCADA Readings in the Recent Window whose Oil Temperature Rise (OTR = gearoiltempc - ambtempc, degC; undefined when either value is missing) is above 45.
- KB-8 Effective RMS Velocity (ERV, mm/s) of a vibration report: rmsvelmms when present; otherwise spectrum -> 'overall' -> 'rms' converted with spectrum -> 'overall' -> 'unit' ('mm/s' as is, 'in/s' x 25.4). A report with neither value has no ERV.
- KB-9 Vibration Severity Zone of a report, from its ERV and sensorpos (limits in mm/s):
  | sensorpos          | 'Alert' from | 'Danger' from |
  | MB (main bearing)  | 4.5          | 7.1           |
  | GBX-HSS, GBX-IMS   | 3.5          | 5.6           |
  | GEN-DE, GEN-NDE    | 2.8          | 4.5           |
  ERV >= Danger limit gives 'Danger', ERV >= Alert limit gives 'Alert', any other ERV gives 'None'. A report without ERV has no zone.
- KB-10 Bearing Defect Indicator (BDI, g): spectrum -> 'env' -> 'bpfo' + 'bpfi' + 'bsf'; a missing value (or a missing spectrum) counts as 0.
- KB-11 Critical Vibration Alert (CVA): a report whose zone is 'Danger', or whose zone is 'Alert' with BDI >= 0.8 and kurtosis above 4 (a missing kurtosis does not qualify).
- KB-12 Vibration Risk: a turbine with at least 2 CVA reports in the Recent Window.
- KB-13 Severe Blade Erosion (inspection): in findings -> 'blades', any blade with 'lep' >= 4, or any blade whose crack is longer than 30 mm (crack -> 'len' in crack -> 'unit', 'mm' or 'cm'; 1 cm = 10 mm). Blades missing from the findings are ignored.
- KB-14 Health Band (only for turbines that are 'Operational' or 'Derated'): 'Red' if the turbine has Vibration Risk or GOC; otherwise 'Amber' if it is an Underperforming Turbine or its most recent (latest inspdate) 'Final' inspection of insptype 'Drone-Blade' shows Severe Blade Erosion; otherwise 'Green'. Written exactly as 'Green', 'Amber' or 'Red'; a row is changed only when its stored value differs. Stopped and decommissioned turbines keep their band.

Vibration review
- KB-15 Vibration Triage: each 'Pending' report in the Recent Window gets reviewstat 'Escalated' if it is a CVA, otherwise 'Reviewed'. Alarm Level Re-baseline: alarmlvl is written as 'None', 'Alert' or 'Danger'; re-baselining a report sets alarmlvl to its Vibration Severity Zone (reports without a zone are left alone), changing only rows whose stored value differs.

Turbine status
- KB-16 Turbine lifecycle: allowed transitions are 'Operational' -> 'Derated', 'Derated' -> 'Operational', 'Operational' or 'Derated' -> 'Stopped', 'Stopped' -> 'Operational' (Return to Service), 'Stopped' -> 'Decommissioned'. Every change adds one turbinestatushist row (turbreg, oldstate, newstate, reasoncode). deratepct is set when entering 'Derated' and becomes NULL when leaving 'Derated'; other transitions leave it unchanged.
- KB-17 Farm Stop Limit: windfarms.stoppedcnt is the number of the farm's turbines in 'Stopped' and must be kept in sync by every transition into or out of 'Stopped'; it may never exceed maxstopped. A stop request (single or bulk) that would exceed it is not carried out at all.
- KB-18 Thermal Derate: every 'Operational' turbine with GOC becomes 'Derated' with deratepct 15, reasoncode 'GOC'.
- KB-19 Vibration Stop: every 'Operational' or 'Derated' turbine with Vibration Risk becomes 'Stopped', reasoncode 'CVA' (all or nothing under the Farm Stop Limit). A manual stop uses reasoncode 'MAN' unless the request names another code.
- KB-20 Return to Service: a 'Stopped' turbine becomes 'Operational' (reasoncode 'RTS') only when it has no Active 'Corrective' ticket. Decommissioning ('Stopped' -> 'Decommissioned', reasoncode 'EOL') cancels all of the turbine's 'Open' and 'Assigned' tickets and is not allowed while one is 'InProgress'.

Maintenance tickets
- KB-21 Active Ticket: tktstatus 'Open', 'Assigned' or 'InProgress'. turbines.openwo stores the number of the turbine's Active Tickets and must be kept in sync. A turbine may have at most one Active ticket of tickettype 'Corrective'; decommissioned turbines have no Active Tickets.
- KB-22 Ticket lifecycle: 'Open' -> 'Assigned' (crewref set), 'Assigned' -> 'InProgress', 'InProgress' -> 'Closed', 'Open' or 'Assigned' -> 'Cancelled' (crewref kept). 'Closed' and 'Cancelled' are final. Every change adds one ticketstatuslog row (ticketref, oldstat, newstat); a new ticket gets one row with oldstat NULL and newstat 'Open'.
- KB-23 Crew Load and capacity: crews.curload stores the number of the crew's tickets in 'Assigned' or 'InProgress' and must be kept in sync. A crew can take tickets only if its crewstat is 'available' in any letter case, every ticket's turbine is in the crew's basefarm, and curload stays at or below maxopentickets afterwards (a bulk assignment is all or nothing).
- KB-24 Corrective Ticket Opening: a new ticket has tickettype 'Corrective', tktstatus 'Open', opendt = the Reporting Date, trigsrc = the trigger ('CVA' or 'GOC'), priority 'P1' for 'CVA' and 'P2' for 'GOC', and no crew, costs, downtime or faultcomp. It is opened only for turbines that are not 'Decommissioned' and have no Active 'Corrective' ticket; several new tickets are numbered in turbreg order.
- KB-25 Ticket Close: an 'InProgress' ticket becomes 'Closed' with the given downtimehrs and actcosteur = round(downtimehrs x the crew's ratehr + sum(qty x unitcosteur of the parts issued in this closure), 2). Parts come only from the partstock depot of the turbine's farm, which must hold the full quantity of every part (otherwise nothing happens); each part issued adds one partissues row (ticketref, partref, farmcode, qty). The turbine's omcosteur (Lifetime O&M Cost) must equal the sum of actcosteur of its 'Closed' tickets (a missing actcosteur counts as 0).
- KB-26 Duplicate Ticket: among the 'Open' tickets of one turbine with the same tickettype, every ticket except the one with the lowest ticketref is a duplicate; duplicates are cancelled.

Alarms and stock
- KB-27 Stale Alarm: an alarmevents row whose ackstat is 'cleared' in any letter case and whose alarmts is before '2026-04-01'. Archiving copies the row unchanged into alarmarchive and deletes it from alarmevents.
- KB-28 Nuisance Alarm group: alarms with the same turbreg and alarmcode of which at least 10 have durmin below 1.0 (a missing durmin does not count). Shelving sets ackstat 'Shelved' on the group's alarms whose ackstat is 'Unack'.
- KB-29 Reorder Alert: a partstock row with qtyonhand <= reorderlvl; reorderflag must be TRUE exactly for these rows (a missing reorderlvl means no alert).
- KB-30 Superseded Draft: a 'Draft' inspection for which a 'Final' inspection of the same turbine and insptype has a later inspdate.

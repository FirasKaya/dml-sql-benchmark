-- Alternative state: KSB-T033's suspect June reading was re-screened (qcflag NULL): it now has GOC.
UPDATE scadareadings SET qcflag = NULL WHERE turbreg = 'KSB-T033' AND lower(qcflag) = 'suspect' AND readts >= '2026-06-01';

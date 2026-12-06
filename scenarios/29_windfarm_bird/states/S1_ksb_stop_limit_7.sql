-- Alternative state: Kestrel Bank may have at most 7 stopped turbines: the Vibration Stop (5 more) is refused.
UPDATE windfarms SET maxstopped = 7 WHERE farmcode = 'KSB';

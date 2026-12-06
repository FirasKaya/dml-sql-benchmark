-- Alternative state: The KSB depot received 3 more P-MBS-110 seal kits: both closures can use one.
UPDATE partstock SET qtyonhand = 4 WHERE farmcode = 'KSB' AND partref = 'P-MBS-110';

-- Alternative state: Two values moved exactly onto / just over a threshold: a KSB-T020 June report at exactly its Danger limit (second CVA: Vibration Risk) and a KSB-T034 June reading with OTR 45.1 (fifth hot reading: GOC).
UPDATE vibrationreports SET rmsvelmms = 5.60 WHERE vibref = 4697;
UPDATE scadareadings SET gearoiltempc = 57.1 WHERE readref = 2544;

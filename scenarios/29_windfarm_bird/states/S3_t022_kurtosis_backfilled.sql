-- Alternative state: The missing kurtosis of KSB-T022's June reports was back-filled (4.80): its bearing report becomes a CVA, so KSB-T022 has Vibration Risk and the KSB Vibration Stop (6 turbines) exceeds the Farm Stop Limit.
UPDATE vibrationreports SET kurtosis = 4.80 WHERE turbreg = 'KSB-T022' AND kurtosis IS NULL AND measts >= '2026-06-01';

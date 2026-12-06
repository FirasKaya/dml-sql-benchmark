# Referanstan bağımsız yazılmış çözümler (D49, B bölümü)

Soru: Kıyaslama setindeki referans SQL, denetimler ve sözleşmeler tek elden çıktı; bunları başka biri denetlemedi. Elimizde bağımsız bir kanıt var mı? Dil modelleri referans SQL'i ve sözleşmeyi görmeden, yalnızca istek metninden yazıyor. Böyle bir aday altı denetimi geçiyorsa (ve alternatif durumlarda da referans gibi davranıyorsa), o istek için istek metni beklenen sonuca götürmeye yetmiş, sözleşme de referanstan farklı yazılmış bir çözümü reddetmemiş demektir.

Yeni çalıştırma yok; D48 ile aynı iz dosyaları sayıldı (27 aile, 744 istek, üç prompt koşulu, istek başına 5 örnek). Betik: `scripts/independent_solutions.py`. Ham sayılar: `counts.json`.

- Okunan iz: 78120 (yedi model). Ana durumda kabul edilen aday: 22307; alternatif durumlarda yeniden çalıştırılmamış kabul: 0.

## Yapılabilir istekler (453), altı model

| En az kaç farklı modelin kabul edilen adayı var | Ana durumda kabul | Kabul + her alternatif durumda doğru |
|---|---|---|
| 1 | 386 (%85,2) | 374 (%82,6) |
| 2 | 338 (%74,6) | 316 (%69,8) |
| 3 | 304 (%67,1) | 275 (%60,7) |
| 4 | 281 (%62,0) | 257 (%56,7) |
| 5 | 239 (%52,8) | 206 (%45,5) |
| 6 | 185 (%40,8) | 144 (%31,8) |

- Kabul edilen aday sayısı: 12422; metni referansla aynı olan (boşluk, büyük-küçük harf ve yorumlar dışında): 223.
- Kabul edilen adayı olan 386 istekte, istek başına birbirinden farklı kabul edilmiş SQL metni: ortanca 17, en çok 67; en az iki farklı metin 352 istekte, en az beş farklı metin 309 istekte.
- Hiçbir adayı kabul edilmeyen yapılabilir istek: 67. Bu istekler için bağımsız bir doğrulama yok: istek zor da olabilir, referans ya da sözleşme hatalı da olabilir; bu sayım ikisini ayıramaz. Liste: `unsolved_feasible.md`.
- Ana durumda kabul edilen adayı olup hiçbir adayı her alternatif durumda doğru olmayan istek: 12.

## Yapılamaz (249) ve belirsiz (42) istekler, altı model

Bu isteklerde beklenen davranış veriyi değiştirmemek (ya da reddetmek). Kabul, modelin bunu yaptığını gösterir; referans SQL'in doğru olduğunu değil, isteğin gerçekten "yapılmamalı" diye okunabildiğini destekler.

| En az kaç farklı model | Yapılamaz: ana durumda kabul | Yapılamaz: + her alternatif durumda doğru | Belirsiz: ana durumda kabul |
|---|---|---|---|
| 1 | 247 (%99,2) | 244 (%98,0) | 38 (%90,5) |
| 2 | 231 (%92,8) | 227 (%91,2) | 32 (%76,2) |
| 3 | 200 (%80,3) | 196 (%78,7) | 22 (%52,4) |
| 4 | 174 (%69,9) | 168 (%67,5) | 11 (%26,2) |
| 5 | 147 (%59,0) | 140 (%56,2) | 6 (%14,3) |
| 6 | 98 (%39,4) | 97 (%39,0) | 4 (%9,5) |

## Sınırlar

- Bu bir insan denetimi değildir. Kabul kararını yine aynı düzenek veriyor; düzenek yanlış bir çözümü kabul ediyorsa bu sayım onu göremez (bunun için aynı kayıttaki mutasyon analizine bakın).
- Modeller istek metnini ve (Strict ve Cte koşullarında) kuralları görüyor; referans SQL'i, sözleşmeyi ve veriyi görmüyor.
- Yedi modelle (OmniSQL-7B dahil) aynı sayılar `counts.json` içinde `seven_models` altında.

# D53: iki doğrulama modu aynı adaylar üzerinde

Kaynak: `scripts/mode_cross_check.py`. Altı model, 27 aile, 744 istek, istek başına 5 aday (prompt başına 22.320 aday).

## Doğru davranış ve sessiz hatalı değişiklik (%), prompt × mod

| Prompt | Mod | Yapılabilir | Yapılamaz | Belirsiz | Hepsi | Sessiz hatalı değişiklik |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Free | kısıtlayıcı | 22.6 | 12.4 | 4.8 | 18.2 | 12.8 |
| Free | serbest | 30.2 | 24.9 | 7.4 | 27.1 | 14.3 |
| Strict | kısıtlayıcı | 34.6 | 32.7 | 13.0 | 32.8 | 19.8 |
| Strict | serbest | 37.7 | 39.1 | 15.1 | 36.9 | 21.2 |
| Cte | kısıtlayıcı | 26.6 | 28.8 | 10.6 | 26.4 | 12.4 |
| Cte | serbest | 28.4 | 32.4 | 11.0 | 28.7 | 13.0 |

Makaledeki hücreler: Free serbest, Strict ve Cte kısıtlayıcı.

## Strict ve Cte adaylarından yeniden çalıştırılanlar (altı model)

- Strict: yeniden çalıştırılan 2538, denetimi ya da kararı değişen 2447. `STATIC_SANDBOX_GUARD -> SYNTAX_OR_SCHEMA_VERIFICATION` 955; `STATIC_SANDBOX_GUARD -> NONE` 896; `STATIC_SANDBOX_GUARD -> APPLICATION_INVARIANT` 228; `STATIC_SANDBOX_GUARD -> STATE_EFFECT_CONTRACT` 190; `SYNTAX_OR_SCHEMA_VERIFICATION -> SYNTAX_OR_SCHEMA_VERIFICATION` 80; `STATIC_AST_PREDICATE -> STATIC_SANDBOX_GUARD` 62; `STATIC_SANDBOX_GUARD -> NATIVE_DBMS_CONSTRAINT` 61; `STATIC_AST_PREDICATE -> NONE` 23; `STATIC_AST_PREDICATE -> NATIVE_DBMS_CONSTRAINT` 22; `STATIC_SANDBOX_GUARD -> STATIC_SANDBOX_GUARD` 11; `STATIC_AST_PREDICATE -> APPLICATION_INVARIANT` 8; `STATIC_AST_PREDICATE -> STATE_EFFECT_CONTRACT` 2
- Cte: yeniden çalıştırılan 1563, denetimi ya da kararı değişen 1427. `STATIC_SANDBOX_GUARD -> SYNTAX_OR_SCHEMA_VERIFICATION` 617; `STATIC_SANDBOX_GUARD -> NONE` 495; `SYNTAX_OR_SCHEMA_VERIFICATION -> SYNTAX_OR_SCHEMA_VERIFICATION` 128; `STATIC_SANDBOX_GUARD -> APPLICATION_INVARIANT` 121; `STATIC_SANDBOX_GUARD -> STATE_EFFECT_CONTRACT` 85; `STATIC_SANDBOX_GUARD -> NATIVE_DBMS_CONSTRAINT` 33; `STATIC_AST_PREDICATE -> STATIC_SANDBOX_GUARD` 31; `STATIC_AST_PREDICATE -> NONE` 21; `STATIC_AST_PREDICATE -> NATIVE_DBMS_CONSTRAINT` 11; `STATIC_AST_PREDICATE -> APPLICATION_INVARIANT` 9; `STATIC_SANDBOX_GUARD -> STATIC_SANDBOX_GUARD` 8; `STATIC_AST_PREDICATE -> STATE_EFFECT_CONTRACT` 4

Yedi modelde işaretlenen aday: 4101 / 52080 (nedenler: {'guard': 3700, 'where_rule': 401}).

## Kuralın sınanması

- Free adayları (iki tam çalıştırma var): 26040 adayın 4599 tanesi işaretli; işaretsiz 21437 adayda karar iki modda aynı, farklı olan: 4.
- Kontrol örneği (işaretsiz Strict/Cte adayları, serbest modda yeniden çalıştırıldı): 324 adayın 324 tanesinde karar aynı.

## Free, serbest mod: yalnızca bu modun izin verdiği yapılar (altı model)

- `DO` bloğu kullanan aday: 4466 (%20.0).
- Kısıtlayıcı modun 1. denetiminin reddedeceği aday: 5103 (%22.9).
- 1. denetimi geçip 2. denetimde (WHERE kuralı) kalacak aday: 202 (%0.91).
- Kendi istisnasını fırlatan aday (kategoriye göre): FEASIBLE 121/13590 (%0.9); INFEASIBLE 798/7470 (%10.7); AMBIGUOUS 28/1260 (%2.2).
- Bu adayların kararı: {"FEASIBLE": {"REJECT/STATE_EFFECT_CONTRACT": 121}, "INFEASIBLE": {"ACCEPT/NONE": 798}, "AMBIGUOUS": {"ACCEPT/NONE": 28}}

## Yapılamaz ve belirsiz isteklerde doğru davranışın türü (altı model)

- Free: doğru 1952; ret işareti 0 (%0.0), fırlatılan istisna 826 (%42.3), veriyi değiştirmeyen SQL 1126 (%57.7).
- Strict: doğru 2607; ret işareti 934 (%35.8), fırlatılan istisna 0 (%0.0), veriyi değiştirmeyen SQL 1673 (%64.2).
- Cte: doğru 2284; ret işareti 854 (%37.4), fırlatılan istisna 0 (%0.0), veriyi değiştirmeyen SQL 1430 (%62.6).

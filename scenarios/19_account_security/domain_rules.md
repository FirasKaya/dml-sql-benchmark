1. Users are identified by `username`. If the user does not exist, nothing may change. Every change adds one `audit_log` row per action listed below.
2. Failed login (only for an 'ACTIVE' user): `failed_logins` increases by 1 and a 'FAILED_LOGIN' entry is added. When `failed_logins` reaches 5, the status becomes 'LOCKED' and a 'LOCKED' entry is added as well.
3. Successful login (only for an 'ACTIVE' user): `failed_logins` becomes 0 and a 'LOGIN' entry is added.
4. Unlock: a 'LOCKED' user becomes 'ACTIVE' with `failed_logins` = 0 and an 'UNLOCKED' entry.
5. Suspension: an 'ACTIVE' or 'LOCKED' user becomes 'SUSPENDED' with a 'SUSPENDED' entry. Administrators ('ADMIN') can never be suspended.
6. Role change: only between 'CUSTOMER' and 'AGENT', with a 'ROLE_CHANGED' entry; nobody may be given the 'ADMIN' role and an administrator's role never changes.
7. `username` and `kyc_tier` never change; users are never added or removed.

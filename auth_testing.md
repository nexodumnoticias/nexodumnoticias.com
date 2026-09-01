# NEXODUM — Auth testing notes

## Admin
- Login: POST /api/auth/login {email, password} -> {token, user}
- Email: admin@nexodum.com
- Password: Martina2013
- GET /api/auth/me (Bearer or cookie)

## Bug fixed (this iteration)
Startup seeding was NON-idempotent: it overwrote the admin's bcrypt hash with ADMIN_PASSWORD on
every boot, clobbering passwords changed via the CMS UI (PUT /api/admin/users/{id}).

Fix:
1. Seeding is now create-only. On startup, if the admin already exists, its password is NEVER
   overwritten (only ensures active=True).
2. Secure one-time reset: env var ADMIN_RESET_PASSWORD resets the admin password ONCE per distinct
   value, tracked by a marker in db.settings (key "admin_reset_marker"). A subsequent UI password
   change is NOT reverted on reboot because the marker still equals the env value.
3. Login now rejects users with active=False (401 "Tu usuario está inactivo").

## Idempotency test (critical)
1. Login as admin (Martina2013) -> 200.
2. Change admin password via CMS: PUT /api/admin/users/{admin_id} {password:"NuevaClave123"} (as admin).
3. Restart backend.
4. Login with "NuevaClave123" must STILL succeed (200) and "Martina2013" must fail (401).
   -> Proves reboot no longer clobbers UI password changes.
5. Restore back to Martina2013 via PUT so shared credentials stay valid.

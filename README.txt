THE LAST CAR STANDING | FINAL EVENT EDITION V4.0

Windows local trial (fresh database; does not import the 10-person pilot):
1. Extract the ZIP, open the folder and type cmd in File Explorer's address bar.
2. Run: python -m pip install -r requirements.txt
3. Run: python server.py
4. Open http://localhost:8000/admin on your laptop and enter the key printed in CMD.
5. Download the QR or share the participant link displayed in the dashboard.
   Local participants must be on the same Wi-Fi; allow Python through Windows Firewall on private networks if necessary.
6. Keep the server running. Data and the local admin key survive restarts in the data folder.
Default maximum is 500. To change before starting: set PLAYER_LIMIT=300 (Windows CMD).

PUBLIC EVENT DEPLOYMENT (not yet deployed)
Use a Docker-capable hosting service or VM with HTTPS reverse proxy, a persistent volume, and one running instance. Do not use ephemeral storage or multiple independent replicas with this SQLite design. Set:
  PORT=8000 (or platform-supplied port)
  DATA_DIR=/data (mount persistent storage here, writable by container user)
  PLAYER_LIMIT=500
  ADMIN_KEY=<strong random secret, minimum 16 characters>
  PUBLIC_URL=https://<your actual public hostname>
Generate a secret with python -c "import secrets; print(secrets.token_urlsafe(32))".
Deploy the Dockerfile, route HTTPS to the app port, and use /health for health checks. Do not expose the unencrypted backend directly to the public internet. Use platform/proxy rate limiting and request limits; permit legitimate burst registrations and do not rely on per-IP restrictions alone (venue participants may share an IP). Choose a hosting plan with sufficient RAM/CPU; keep the instance awake throughout the event. Verify public QR with cellular data, then test the actual deployed service using authorized synthetic registrations before the event. The local load test does not prove hosted capacity.

Organizer: /admin. Search, see brand totals, download QR and CSV. Keep the key and CSV confidential. No participant list is public. Emails are normalized and unique but not ownership-verified; there is no email delivery or login. A random browser token restores the assignment; on another browser the same email is rejected rather than exposing the original registration. For lost browser storage, contact organizer. Names and emails are personal information: use an approved hosting service, provide a suitable privacy notice, limit access and set a retention period; delete data and backups when no longer required. For a new event use the dashboard controls below.

Vehicle assignment: 33 model labels (some historical), 25 Stellantis models, 8 others. Random order within balanced groups of four (3 Stellantis, 1 other); model assignment random among least-used models. Illustrations are generic, not official photographs. Game rounds and winners are handled manually. No automated elimination.

Test: python test_load.py (uses disposable data and a temporary port, 520 attempts with 100 client worker threads). Do not run against real participant data. For backup, stop the server before copying the data directory, or use SQLite's backup API. Never publish the data folder or admin key in a repository.

EVENT REHEARSAL AND RESET
1. Deploy and confirm the public HTTPS URL and QR on mobile data.
2. Open registration, test with 10–15 people, and verify the organizer count.
3. Click Close registration. Existing participants can still see their assignment.
4. Download CSV if you need the test records (keep it private).
5. Click Reset game and type RESET in the confirmation prompt. This permanently deletes all current registrations from the active database, restarts IDs at 1 and invalidates old assignments. Registration stays CLOSED. The URL, QR and organizer key remain unchanged. Existing browser tabs update within about 5 seconds when connected; old screenshots cannot be revoked.
6. Verify 0 registrations. Leave registration closed overnight.
7. On event day click Open registration. Test participants can register again with the same email. Close registration when ready to start the manual game. Export final CSV.
Controls and event generation persist across restarts. Reset is not a secure erasure of backups or database remnants.

V4 UPDATE: Approved participant theme, embedded optimized banner artwork, revised 33-model catalogue. Existing databases store model indices. CLOSE and RESET V3 registrations before deploying V4; do not migrate active registrations. Same environment variables, domain and volume. Admin interface unchanged.

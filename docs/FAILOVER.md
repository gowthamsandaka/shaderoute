# ShadeRoute free-tier standby and failover

## Current status

**Standby is not provisioned.** Creating the personal Free Neon project
`shaderoute-standby` is reserved to the account owner. Prepared scripts and a
conditional refresh step are not a working standby. No paid resource is allowed.
The current primary remains `shaderoute` / `production`, fixed at 0.25 CU.

## One-time preparation

1. In the personal Neon console create **shaderoute-standby**, **Free**, preferably
   in a different available region. Create database **shaderoute** on its
   production branch. Set compute min=max=0.25 CU; leave five-minute suspension.
2. Save the owner connection URL privately as `NEON_STANDBY_DATABASE_URL` in
   ignored `.env`, plus its exact hostname as `NEON_STANDBY_HOST`. Keep mode 600.
   Never put the URL/password in a command line, report, screenshot or Git.
3. Build the operator image beforehand: `docker build -t shaderoute-worker worker`.
   With the primary and empty standby accessible, copy a consistent full snapshot:

   ```bash
   docker run --rm -v "$PWD:/project" \
     shaderoute-worker python /project/scripts/migrate_neon.py --standby
   ```

   This reads primary Neon, not local Postgres. All eight tables are copied with
   counts/content hashes and pipeline sequence verified, in one transaction.
   Separate restricted reader/refresh passwords are generated in `.env`.
   **Never rerun into a populated target after an ambiguous result.**
4. Transfer only the standby refresh host/password into repository secrets
   `NEON_STANDBY_DB_HOST` and `NEON_STANDBY_DB_PASSWORD`. Do not transfer the owner
   URL or reader password into CI. Set repository variable
   `NEON_STANDBY_READY=true` **only after successful clone and reader preflight**.
   The three-hour workflow then refreshes both databases with mandatory TLS.
   A failed standby refresh fails visibly; it is not silently treated as success.
5. Run the failover script without `--apply` against standby and verify the full
   clone. Keep the prepared operator image, private reader credentials and personal
   Grafana service token available securely on the operator machine. Without these
   prerequisites a five-minute recovery cannot be promised.

## Switch to the prepared standby: target under five minutes

Only start when standby preparation and recent refresh succeeded. An independent
project has separate quotas, but does not bypass account-wide/provider outages.

1. **0:00-0:30:** confirm incident scope, personal stack and standby refresh status.
   Open the existing datasource:
   https://gowthamb1711.grafana.net/connections/datasources/edit/fg90un5lo1iiof
2. **0:30-2:00:** from the prepared repository/operator machine run:

   ```bash
   docker run --rm -v "$PWD:/project:ro" \
     shaderoute-worker python /project/scripts/failover_neon.py standby --apply
   ```

   The script preflights encrypted reader access, eight routes, 2,943 samples,
   all 104 replay summaries and denied write/create privileges. It verifies the
   personal stack, datasource identity and ShadeRoute folder, then issues exactly
   one datasource PUT. It preserves UID **fg90un5lo1iiof**, name and public link.
   It sets the standby host, `shaderoute_reader`, database `shaderoute`, SSL
   `require`, PDC disabled, and supplies only the standby reader password privately.
3. **2:00-3:00:** require saved settings, datasource health **OK** and a populated
   anonymous panel. These are read back by the script. No dashboard recreation or
   public-share regeneration is needed.
4. **3:00-5:00:** open the unchanged public URL and dispatch **Public datasource
   health**. Full Cloud validation can follow recovery:

   ```bash
   python3 scripts/check_public.py
   python3 scripts/validate_dashboards.py --cloud-only
   ```

   Public URL:
   https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68

This is a prepared-operation target, **not a tested recovery guarantee** until the
standby exists and a timed switch/restore drill succeeds. API timeouts or errors
stop the script. Never replay a possibly accepted PUT; read the saved datasource
and reconcile first. No automatic failover or destructive resynchronization occurs.

## Deliberate rollback

After verifying primary health and data, use the same preflight/readback path:

```bash
docker run --rm -v "$PWD:/project:ro" \
  shaderoute-worker python /project/scripts/failover_neon.py primary --apply
```

Do not roll back blindly after an ambiguous write. Both refreshes continue while
standby is enabled, regardless of which datasource target serves Grafana.

## Notifications and inactivity

- **Public datasource health** runs every six hours and fails when any of the
  13 query panels errors or returns empty data; it checks the real anonymous API.
- Enable **Actions > failed workflow notifications > email** in personal GitHub
  [notification settings](https://github.com/settings/notifications). A failed job
  is visible even if email preferences/delivery are not configured.
- **Monthly schedule keep-alive** updates only `docs/last_healthcheck.md` with the
  actual health outcome, including failures, then fails visibly if unhealthy.
  This mitigates the 60-day inactivity rule; it
  cannot guarantee schedules are never delayed, disabled manually or stopped by
  GitHub. If it fails, inspect/re-enable workflows and make a deliberate commit.

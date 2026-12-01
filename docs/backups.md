# Recover the live site without Render

Run the nightly backup on an always-on machine you control outside Render. The backup archives live on that machine or on private storage it mounts. The job pulls over SSH, so PostgreSQL can remain private on Render and the backup storage credentials stay off Render. Use encrypted storage and restrict access. The archives contain account password hashes and private membership applications as well as public compositions.

## Set up the nightly job

1. On the backup machine, use Python 3.12 or later and OpenSSH. Keep a checkout of this repo there. Add the backup machine's dedicated SSH public key in the Render account that operates the site. From the service's **Connect > SSH** dialog, get its SSH destination and verify the server fingerprint against Render's documentation. Configure an SSH host alias such as `songhymn-render` for that destination and identity. Test the SSH connection from the same account that will run the job.
2. Run a manual pull. The command creates a private backup directory if needed, downloads the archive, verifies it, and only then replaces the temporary download with a dated backup. Successful runs prune dated backups older than 30 days by default.

   ```sh
   python3 /path/to/SongHymnComposition/scripts/backup_site.py pull songhymn-render /private/backup/songhymn
   ```

3. Schedule that exact command nightly on the backup machine. For example, on a machine running cron, choose a time outside the deployment window and use absolute paths:

   ```cron
   15 2 * * * /usr/bin/python3 /path/to/SongHymnComposition/scripts/backup_site.py pull songhymn-render /private/backup/songhymn
   ```

   Configure an independent dead-man monitor to alert you if a backup hasn't completed in 26 hours. Supply its private HTTPS success endpoint as `BACKUP_HEARTBEAT_URL` in the scheduled job's environment. The script sends a heartbeat only after it has verified and saved an archive. Keep the endpoint out of Git. With nightly backups, a sudden outage between successful backups can cost up to a day's changes.

The archive contains PostgreSQL schema and data, the recordings referred to by the same database snapshot, and the timestamp and deployed Git commit in `manifest.json`. It relies on committed recordings being retained at their original paths. If an expected file is missing or the download is incomplete, the run fails and leaves the preceding backups available.

## Test and restore

1. On the backup machine, unpack a verified archive into a new private directory:

   ```sh
   python3 scripts/backup_site.py unpack /private/backup/songhymn/songhymn-EXAMPLE.tar.gz /private/restore/songhymn
   ```

2. Read `manifest.json` and check out its `git_commit` from GitHub. Provision an **empty** PostgreSQL database on your recovery host. Use PostgreSQL 17 or a compatible newer server with matching client tools. Set `PGHOST`, `PGPORT`, `PGUSER`, and `PGDATABASE` for the empty database, and provide its password through a private PostgreSQL password file. Then run:

   ```sh
   pg_restore --single-transaction --exit-on-error --no-owner --no-privileges /private/restore/songhymn/database.dump
   ```

   Restore before running migrations or starting the app against the recovery database. An error rolls back the database restore.
3. Move the extracted `media/` directory to persistent storage on the new host and set `MEDIA_ROOT` to its absolute path. Configure `DATABASE_URL`, a new `SECRET_KEY`, `DEBUG=0`, and `ALLOWED_HOSTS`. Configure the replacement host's HTTPS proxy to set and sanitize the forwarded protocol header. Start the checked-out release. Existing passwords work with restored accounts. Users may have to sign in again with a new secret key.
4. Before routing live traffic to the recovery site, verify an admin sign-in, a hymn and its history, and audio playback and seeking. Exercise this on an isolated instance before launch and periodically afterward.

Keep your GitHub access, backup machine access, and any domain registrar credentials available separately from Render. For emergency SQL inspection use `python manage.py dbshell` from the web service shell, which includes `psql`. Use a restored copy to rehearse any changes. Direct database writes bypass workflow and audit logic.

[Render SSH and host fingerprints](https://render.com/docs/ssh) · [PostgreSQL backup and restore](https://render.com/docs/postgresql-backups)

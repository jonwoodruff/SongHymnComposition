# Deploy Song & Hymn on Render

The Blueprint defines one paid Docker web service and a paid PostgreSQL 17 database in Frankfurt. The database is reachable over Render's private network. The web service mounts a 1 GB persistent disk at `/var/data` and stores recordings under `/var/data/media`. Review the region and paid resources before applying the Blueprint. Render's disk must remain attached to preserve recordings. A disk-backed service has a short interruption on redeploy.

1. Get the deployment commits onto the GitHub repository's `main` branch. In Render, choose **New > Blueprint**, connect the repository, and review the resources before applying. The initial deploy runs automatically. For later releases, select **Manual Deploy** on the service when ready.
2. Render supplies `DATABASE_URL`, a generated `SECRET_KEY`, and `RENDER_EXTERNAL_HOSTNAME`. Keep secrets in Render. The image already contains collected static files and BarMaker's browser bundle. Render runs migrations before starting Gunicorn and checks database connectivity through `/healthz/`.
3. On the web service's **Shell** tab, run `python manage.py createsuperuser`. Sign in to `/admin/` using the new account. Approve regular membership requests via **Memberships**. Local accounts, hymns, and recordings do not transfer with the deployment.
4. Verify the public site and guide, a signup and approval, a saved composition, and an uploaded recording that can play and seek over HTTPS. After a redeploy, verify the same data and audio remain available.
5. Configure the [off-site backup job](backups.md) and test recovery before inviting contributors.
6. For a custom domain, verify it in Render and set `ALLOWED_HOSTS` to the custom hostname(s), separated by commas. The Render hostname is already allowed. Django trusts Render's HTTPS proxy header and expects same-origin form submissions.

Keep using `.venv/bin/python manage.py runserver` locally. Without `DATABASE_URL` Django uses the local SQLite database, and without `MEDIA_ROOT` it uses the local `media/` folder.

[Render Blueprints](https://render.com/docs/blueprint-spec) · [Persistent disks](https://render.com/docs/disks) · [Render Shell](https://render.com/docs/ssh)

"""Stream a PostgreSQL snapshot and its referenced recordings to stdout."""

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from psycopg.conninfo import conninfo_to_dict

from songs.models import Recording


class Command(BaseCommand):
    help = "Write a site backup (.tar.gz) to stdout. Redirect it to a private file."
    requires_system_checks = []

    def handle(self, *args, **options):
        database_url = os.environ.get('DATABASE_URL')
        commit = os.environ.get('RENDER_GIT_COMMIT') or os.environ.get('BACKUP_GIT_COMMIT')
        if connection.vendor != 'postgresql' or not database_url:
            raise CommandError('A PostgreSQL DATABASE_URL is required.')
        if not commit or len(commit) != 40 or any(char not in '0123456789abcdef' for char in commit):
            raise CommandError('Set BACKUP_GIT_COMMIT to the deployed Git SHA outside Render.')

        try:
            with tempfile.TemporaryDirectory(prefix='songhymn-backup-') as work:
                dump = Path(work) / 'database.dump'
                # Use a private libpq service file so the password stays out of argv.
                parameters = conninfo_to_dict(database_url)
                if any('\n' in value or '\r' in value or value != value.strip()
                       for value in parameters.values()):
                    raise CommandError('PostgreSQL connection settings cannot be written to a service file.')
                service_file = Path(work) / 'pg_service.conf'
                with os.fdopen(os.open(service_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as service:
                    service.write('[songhymn_backup]\n')
                    for key, value in parameters.items():
                        service.write(f'{key}={value}\n')
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
                        cursor.execute('SELECT pg_export_snapshot()')
                        snapshot, = cursor.fetchone()
                    created_at = datetime.now(timezone.utc).isoformat()
                    files = list(Recording.objects.order_by('file').values_list('file', 'size'))
                    subprocess.run(
                        ['pg_dump', '--dbname=service=songhymn_backup', '--format=custom', '--no-owner', '--no-privileges',
                         '--lock-wait-timeout=30s', f'--snapshot={snapshot}', f'--file={dump}'],
                        env={**os.environ, 'PGSERVICEFILE': str(service_file)}, check=True,
                        stdout=sys.stderr,
                    )

                # Uploads use unique names and committed recording files are retained.
                # The shared snapshot excludes uploads committed after the database dump began.
                media = {}
                root = settings.MEDIA_ROOT.resolve()
                for name, size in files:
                    relative = PurePosixPath(name)
                    path = root / relative
                    if (relative.is_absolute() or '..' in relative.parts
                            or not path.resolve().is_relative_to(root)
                            or not path.is_file() or path.stat().st_size != size):
                        raise CommandError(f'Missing or invalid recording: {name}')
                    media[name] = size

                manifest = {
                    'format': 1,
                    'created_at': created_at,
                    'git_commit': commit,
                    'database_bytes': dump.stat().st_size,
                    'recordings': media,
                }
                with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz') as archive:
                    data = json.dumps(manifest, indent=2).encode()
                    entry = tarfile.TarInfo('manifest.json')
                    entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
                    archive.add(dump, arcname='database.dump')
                    for name in media:
                        archive.add(root / name, arcname=f'media/{name}')
        except (OSError, subprocess.CalledProcessError) as error:
            raise CommandError(f'Backup could not complete: {error}') from error

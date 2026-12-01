#!/usr/bin/env python3
"""Pull and verify a site backup from Render, or unpack one for recovery."""

import argparse
import gzip
import json
import os
import re
import subprocess
import tarfile
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from urllib.request import urlopen

BACKUP_NAME = re.compile(r'songhymn-\d{8}T\d{12}Z\.tar\.gz')
REMOTE_COMMAND = 'cd /app && python manage.py backup_site --no-color'


def check_archive(path, destination=None):
    """Read every byte (including the gzip checksum) and validate the manifest."""
    with gzip.open(path, 'rb') as data, tarfile.open(fileobj=data, mode='r|') as archive:
        members = iter(archive)
        entry = next(members, None)
        if not entry or entry.name != 'manifest.json' or not entry.isfile():
            raise ValueError('Backup manifest is missing.')
        with archive.extractfile(entry) as source:
            manifest = json.load(source)
        if manifest['format'] != 1 or not re.fullmatch(r'[0-9a-f]{40}', manifest['git_commit']):
            raise ValueError('Unsupported backup manifest.')
        expected = {'database.dump': manifest['database_bytes']}
        for name, size in manifest['recordings'].items():
            relative = PurePosixPath(name)
            if relative.is_absolute() or '..' in relative.parts or str(relative) != name or name == '.':
                raise ValueError(f'Invalid recording path: {name}')
            expected[f'media/{name}'] = size
        for entry in members:
            if not entry.isfile() or expected.pop(entry.name, None) != entry.size:
                raise ValueError(f'Unexpected or incomplete archive entry: {entry.name}')
            if destination is not None:
                archive.extract(entry, destination, filter='data')
        if expected:
            raise ValueError('Backup is missing entries.')
        while data.read(1024 * 1024):
            pass
    if destination is not None:
        (destination / 'media').mkdir(exist_ok=True)
        (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def pull(host, directory, keep_days):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_mode & 0o077:
        raise ValueError(f'Backup directory must be private (chmod 700): {directory}')
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    final = directory / f'songhymn-{timestamp}.tar.gz'
    with tempfile.NamedTemporaryFile(dir=directory, prefix='.incoming-', delete=False) as temporary:
        path = Path(temporary.name)
        try:
            subprocess.run(
                ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                 '-o', 'ConnectTimeout=30', '-o', 'ServerAliveInterval=30',
                 '-o', 'ServerAliveCountMax=3', '--', host, REMOTE_COMMAND],
                stdout=temporary, check=True, timeout=3600,
            )
            temporary.flush()
            manifest = check_archive(path)
            os.fsync(temporary.fileno())
            path.rename(final)
        finally:
            path.unlink(missing_ok=True)
    cutoff = datetime.now(timezone.utc) - timedelta(days=keep_days)
    for item in directory.iterdir():
        if BACKUP_NAME.fullmatch(item.name) and item.is_file() and not item.is_symlink():
            created = datetime.strptime(item.name, 'songhymn-%Y%m%dT%H%M%S%fZ.tar.gz')
            if created.replace(tzinfo=timezone.utc) < cutoff:
                item.unlink()
    print(f'Saved {final} from {manifest["git_commit"]}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    download = commands.add_parser('pull', help='Download a backup over Render SSH')
    download.add_argument('ssh_host', help='Render SSH destination or a configured SSH host alias')
    download.add_argument('directory', type=Path)
    download.add_argument('--keep-days', type=int, default=30)
    verify = commands.add_parser('verify', help='Verify an existing archive')
    verify.add_argument('archive', type=Path)
    unpack = commands.add_parser('unpack', help='Verify and unpack to a new private directory')
    unpack.add_argument('archive', type=Path)
    unpack.add_argument('destination', type=Path)
    options = parser.parse_args()
    os.umask(0o077)
    try:
        if options.command == 'pull':
            if options.keep_days < 1:
                parser.error('--keep-days must be at least 1')
            heartbeat = os.environ.get('BACKUP_HEARTBEAT_URL')
            if heartbeat and urlsplit(heartbeat).scheme != 'https':
                parser.error('BACKUP_HEARTBEAT_URL must use HTTPS')
            pull(options.ssh_host, options.directory, options.keep_days)
            if heartbeat:
                try:
                    with urlopen(heartbeat, timeout=15):
                        pass
                except OSError:
                    parser.exit(1, 'Backup saved, but the monitoring heartbeat failed.\n')
        elif options.command == 'verify':
            manifest = check_archive(options.archive)
            print(f'Valid archive from {manifest["created_at"]}, commit {manifest["git_commit"]}')
        else:
            destination = options.destination
            if destination.exists() or destination.is_symlink():
                raise ValueError(f'Restore directory must not exist: {destination}')
            with tempfile.TemporaryDirectory(dir=destination.parent, prefix='.unpack-') as work:
                staged = Path(work) / 'restore'
                staged.mkdir(mode=0o700)
                check_archive(options.archive, staged)
                staged.rename(destination)
            print(f'Unpacked verified backup to {destination}')
    except (OSError, EOFError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Backup operation failed: {error}\n')


if __name__ == '__main__':
    main()

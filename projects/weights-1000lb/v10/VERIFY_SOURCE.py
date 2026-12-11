#!/usr/bin/env python3
"""Verify vendor source; optionally retrieve only missing locked implementation files.
No git writes, dispatches, renders, audits, or credential prompts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / 'SOURCE_LOCK.json').read_text(encoding='utf-8'))
REPO = LOCK['repository']
COMMIT = LOCK['commit']
PREFIX = f'{REPO.split("/")[1]}-{COMMIT}/'


def blob_sha(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def checked(path, data):
    expected = LOCK['files'][path]['git_blob_sha']
    if blob_sha(data) != expected:
        raise ValueError(f'Git blob mismatch: {path}')
    return data


def validate_path(path):
    p = PurePosixPath(path)
    if p.is_absolute() or '..' in p.parts or not re.fullmatch(r'[A-Za-z0-9_./-]+', path):
        raise ValueError(f'Unsafe source path: {path}')
    return ROOT / 'vendor' / path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--group', choices=tuple(LOCK['groups']), default='core')
    source = p.add_mutually_exclusive_group()
    source.add_argument('--fetch', action='store_true', help='Download missing locked raw files')
    source.add_argument('--checkout', type=Path, help='Read exact committed bytes from a local git repository')
    source.add_argument('--archive', type=Path, help='Read exact paths from a downloaded pinned GitHub ZIP')
    args = p.parse_args()
    for path, expected in LOCK['package_runtime_sha256'].items():
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Packaged runtime integrity mismatch: {path}')
    paths = LOCK['groups'][args.group]
    missing = []
    for path in paths:
        dest = validate_path(path)
        if dest.is_file():
            checked(path, dest.read_bytes())
        else:
            missing.append(path)
    if missing and not (args.fetch or args.checkout or args.archive):
        p.exit(2, 'Missing locked source (not ready):\n' + '\n'.join(missing) + '\nUse --fetch, --checkout, or --archive.\n')
    data = {}
    if args.archive and missing:
        with zipfile.ZipFile(args.archive) as archive:
            for path in missing:
                key = PREFIX + path
                if archive.namelist().count(key) != 1:
                    raise ValueError(f'Missing/duplicate locked archive path: {key}')
                data[path] = checked(path, archive.read(key))
    elif args.checkout:
        for path in missing:
            raw = subprocess.check_output(['git', '-C', str(args.checkout), 'show', f'{COMMIT}:{path}'], timeout=30)
            data[path] = checked(path, raw)
    elif args.fetch:
        for path in missing:
            url = f'https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}'
            request = urllib.request.Request(url, headers={'User-Agent':'render-control-source-lock'})
            with urllib.request.urlopen(request, timeout=20) as response:
                raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError(f'Source unexpectedly large: {path}')
            data[path] = checked(path, raw)
    # Validate the entire requested group before writing any recovered source.
    for path, raw in data.items():
        dest = validate_path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(raw)
        try:
            if dest.exists():
                checked(path, dest.read_bytes())
            else:
                os.replace(temp, dest)
        finally:
            temp.unlink(missing_ok=True)
    for path in paths:
        checked(path, validate_path(path).read_bytes())
    print(f'PASS source lock: {len(paths)} files; group={args.group}; commit={COMMIT}')


if __name__ == '__main__':
    main()

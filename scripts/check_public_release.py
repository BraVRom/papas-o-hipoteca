#!/usr/bin/env python3
"""Fail closed before publishing a working tree that contains obvious secrets."""
import argparse
import re
from pathlib import Path

IGNORED_DIRS = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', '.pytest_cache', '_site', 'build', 'dist'}
SENSITIVE_NAMES = {'.netrc', '.npmrc', 'credentials.json', 'secrets.json'}
SENSITIVE_SUFFIXES = {'.pem', '.p12', '.pfx', '.key', '.kdbx'}
PATTERNS = (
    ('private key', re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----')),
    ('AWS access key ID', re.compile(rb'\bAKIA[0-9A-Z]{16}\b')),
    ('GitHub token', re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{20,}\b')),
    ('GitHub fine-grained token', re.compile(rb'\bgithub_pat_[A-Za-z0-9_]{20,}\b')),
    ('Slack token', re.compile(rb'\bxox[baprs]-[A-Za-z0-9-]{10,}\b')),
    ('Google API key', re.compile(rb'\bAIza[0-9A-Za-z_-]{30,}\b')),
    ('Stripe live secret key', re.compile(rb'\bsk_live_[0-9A-Za-z]{16,}\b')),
)
MAX_FILE_BYTES = 50 * 1024 * 1024
OVERLAP = 512

def sensitive_filename(path):
    name = path.name.lower()
    if name == '.env' or (name.startswith('.env.') and name != '.env.example'):
        return True
    if name.endswith('.pub'):
        return False
    if name in SENSITIVE_NAMES or path.suffix.lower() in SENSITIVE_SUFFIXES:
        return True
    if name.startswith(('id_rsa', 'id_ed25519', 'id_ecdsa', 'id_dsa')):
        return True
    return False

def scan_file(path):
    try:
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            return ['file exceeds 50 MiB; review before publishing']
        found = set()
        tail = b''
        with path.open('rb') as stream:
            while True:
                chunk = stream.read(64 * 1024)
                if not chunk:
                    break
                block = tail + chunk
                for label, pattern in PATTERNS:
                    if pattern.search(block):
                        found.add(label)
                tail = block[-OVERLAP:]
        return sorted(found)
    except OSError as exc:
        return [f'cannot inspect file ({type(exc).__name__})']

def find_violations(root):
    root = Path(root).resolve()
    violations = []
    for path in root.rglob('*'):
        relative = path.relative_to(root)
        if any(part in IGNORED_DIRS for part in relative.parts):
            continue
        if path.is_symlink():
            violations.append((str(relative), 'symbolic link in publish tree'))
            continue
        if not path.is_file():
            continue
        if sensitive_filename(path):
            violations.append((str(relative), 'sensitive filename'))
            continue
        for finding in scan_file(path):
            violations.append((str(relative), finding))
    return sorted(violations)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    violations = find_violations(args.root)
    if violations:
        print('Publicación bloqueada: se requiere revisar estos archivos:')
        for filename, reason in violations:
            print(f' - {filename}: {reason}')
        return 1
    print('Publicación: no se detectaron secretos conocidos ni archivos sensibles.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())

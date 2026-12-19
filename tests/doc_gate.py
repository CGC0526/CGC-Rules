"""Strict, fail-closed classification for README-only editorial changes."""
import os
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

LINK = re.compile(r'\]\(\s*<?([^\s)>]+)>?|(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)
URL = re.compile(r'https?://[^\s<>"\')]+')
NUMBER = re.compile(r'\d[\d,.]*')
ALLOW = 'README.md'


def git(*args):
    return subprocess.check_output(['git', *args], stderr=subprocess.DEVNULL)


def targets(text):
    return sorted(a or b for a, b in LINK.findall(text))


def editorial(old, new):
    # Only text editing: no changing links, numbers, markup shape or embedded content.
    return (targets(old) == targets(new)
            and URL.findall(old) == URL.findall(new)
            and NUMBER.findall(old) == NUMBER.findall(new)
            and not re.search(r'(?im)^\s*\[[^\]]+\]:|<script|<iframe|<object|<embed', new))


def allowed_changes(raw):
    return raw == b'M\0README.md\0'


def classify():
    try:
        event = os.environ.get('EVENT_NAME')
        base = os.environ.get('BASE_SHA', '')
        if event not in {'push', 'pull_request'} or not re.fullmatch('[0-9a-f]{40}', base) or base == '0'*40:
            return False
        if not allowed_changes(git('diff', '--name-status', '-z', '--no-renames', base, 'HEAD', '--')):
            return False
        if git('ls-tree', base, ALLOW).split()[:2] != git('ls-tree', 'HEAD', ALLOW).split()[:2]:
            return False
        old = git('show', f'{base}:{ALLOW}').decode()
        new = git('show', f'HEAD:{ALLOW}').decode()
        return editorial(old, new)
    except (OSError, UnicodeError, subprocess.CalledProcessError, ValueError):
        return False


def verify_links():
    for link in targets(Path(ALLOW).read_text()):
        parsed = urlsplit(link)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        path = Path(unquote(parsed.path))
        if path.is_absolute() or '..' in path.parts or not path.exists():
            raise ValueError(f'invalid local README link: {link}')
    print('README local links verified')


class Tests(unittest.TestCase):
    def test_paths(self):
        self.assertTrue(allowed_changes(b'M\0README.md\0'))
        for path in ('docs/catalog.csv','MAINTENANCE.md','DESIGN-STANDARD.md','tests/check.py',
                     'rules/services.tsv','.github/workflows/check.yml','web/index.html','docs/USAGE.md'):
            self.assertFalse(allowed_changes(b'M\0'+path.encode()+b'\0'))
            self.assertFalse(allowed_changes(b'M\0README.md\0M\0'+path.encode()+b'\0'))
        for status in ('A','D','T','R'):
            self.assertFalse(allowed_changes(status.encode()+b'\0README.md\0'))
        self.assertFalse(allowed_changes(b''))
    def test_content(self):
        self.assertTrue(editorial('Old [link](docs/A.md) 3.1','New [link](docs/A.md) 3.1'))
        for pair in [('a 1','a 2'),('[x](old)','[x](new)'),('a','<script>'),('a','[key]: url')]:
            self.assertFalse(editorial(*pair))


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--classify']:
        print('light' if classify() else 'full')
    elif sys.argv[1:] == ['--links']:
        verify_links()
    else:
        unittest.main()

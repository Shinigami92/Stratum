"""How large the repository is on GitHub, and what the next commit adds: python Tools/repo_size.py [limit in GB]

Counts what GitHub counts: every version of every large file (Git LFS) in all commits, plus the normal git data.
Ends with exit code 1 when the next push would go over the limit. Large files can't be taken back from GitHub without
deleting the repository, so this has to run before a push and not after it.
"""
import collections
import pathlib
import re
import subprocess
import sys

GB = 10 ** 9
MB = 10 ** 6
LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
WARN = 0.7
ROOT = pathlib.Path(__file__).resolve().parent.parent
POINTER = re.compile(rb'oid sha256:(\w+)\nsize (\d+)')


def git(*args, data=None):
    return subprocess.run(['git', '-C', str(ROOT), *args], input=data, stdout=subprocess.PIPE, check=True).stdout


def pointers(blobs):
    """Large files behind these blobs: blob -> (id, size). Other blobs are left out."""
    sizes = git('cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)', data='\n'.join(blobs).encode()).split(b'\n')
    small = [l.split()[0] for l in sizes if l and l.split()[1] == b'blob' and int(l.split()[2]) < 300]
    raw, at, found = git('cat-file', '--batch', data=b'\n'.join(small)), 0, {}
    while at < len(raw):
        end = raw.index(b'\n', at)
        name, _, size = raw[at:end].split()
        match = POINTER.search(raw, end, end + 1 + int(size))
        if match:
            found[name.decode()] = (match[1].decode(), int(match[2]))
        at = end + 2 + int(size)
    return found


paths = dict(l.split(' ', 1) for l in git('rev-list', '--objects', '--branches', '--tags', '--remotes').decode('utf-8', 'replace').splitlines() if ' ' in l)
large = {}
for blob, (oid, size) in pointers(list(paths)).items():
    large[oid] = (size, paths[blob])
packed = dict(l.split(': ') for l in git('count-objects', '-v').decode().splitlines())
plain = (int(packed['size']) + int(packed['size-pack'])) * 1024
committed = plain + sum(s for s, _ in large.values())

# Everything changed or new counts in full: a large file is stored again even when only one byte is different.
changed = []
for entry in filter(None, git('status', '--porcelain', '-z', '--no-renames', '--untracked-files=all').decode('utf-8', 'replace').split('\0')):
    file = ROOT / entry[3:]
    if file.is_file():
        changed.append((file.stat().st_size, entry[3:]))
after = committed + sum(s for s, _ in changed)

print(f'in all commits: {committed / GB:.2f} GB ({len(large)} large files, {plain / MB:.0f} MB normal git data)')
print(f'not committed:  {(after - committed) / GB:.2f} GB in {len(changed)} files')
print(f'after a commit: {after / GB:.2f} GB of {LIMIT:g} GB')
for size, name in sorted(changed, reverse=True)[:5]:
    print(f'    {size / MB:7.1f} MB  {name}')

if after > LIMIT * GB * WARN:
    kinds = collections.Counter()
    for size, name in large.values():
        kinds[name] += size
    print('most space over all versions:')
    for name, size in kinds.most_common(8):
        print(f'    {size / MB:7.1f} MB  {name}')
if after > LIMIT * GB:
    sys.exit(f'TOO LARGE: over {LIMIT:g} GB, do not push')
print('WARNING: close to the limit' if after > LIMIT * GB * WARN else 'OK')

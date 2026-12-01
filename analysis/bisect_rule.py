#!/usr/bin/env python3
"""Find the first first-parent commit of HEAD whose file `path` matches `pattern` (case-insensitive regex),
by binary search along the first-parent chain (assumes the text, once added, stays). Prints sha, author date,
committer date, subject. Works on treeless clones: each probe fetches one tree path and one blob.
Usage: python3 -I bisect_rule.py <clone_dir> <path> <pattern> [--since YYYY-MM-DD]
"""
import re, subprocess, sys

def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=1800)
    return p.returncode, p.stdout

d, path, pat = sys.argv[1], sys.argv[2], re.compile(sys.argv[3], re.I)
since = sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else None
args = ["git", "rev-list", "--first-parent", "--reverse", "HEAD"] + ([f"--since={since}"] if since else [])
chain = run(args, d)[1].split()

def ok(i):
    rc, txt = run(["git", "show", f"{chain[i]}:{path}"], d)
    return rc == 0 and bool(pat.search(txt))

if not chain or not ok(len(chain) - 1):
    print("NOT_AT_HEAD"); sys.exit(1)
lo, hi = 0, len(chain) - 1
if ok(0):
    print("PRESENT_AT_START", chain[0]); sys.exit(2)
while hi - lo > 1:
    mid = (lo + hi) // 2
    if ok(mid): hi = mid
    else: lo = mid
rc, meta = run(["git", "show", "-s", "--format=%H|%aI|%cI|%s", chain[hi]], d)
print(meta.strip())

#!/usr/bin/env python3
"""Freeze batch, step 1: texts for the second coder's smaller sheet and for the first coding of new items.

(a) Agent-instruction files that set a repository's family: the file at the commit of its adoption-day version
    (the commit in build/items_A.csv; Sunshine's commit is found here).
(b) Registry refresh candidates (coding/registry_refresh_candidates.csv): the commit that brought the rule into the
    default branch and the text of every changed file that mentions AI.

Clones are partial (treeless, objects fetched on demand; LLVM shallow) under freeze/clones. Output: freeze/texts/<key>.txt and freeze/texts.json.
Usage: python3 -I fetch_texts.py
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import passagelib as pl
PA = os.path.dirname(HERE)
CL, TX = f"{HERE}/clones", f"{HERE}/texts"
os.makedirs(CL, exist_ok=True); os.makedirs(TX, exist_ok=True)

def run(args, cwd=None, timeout=3600):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=timeout)
    return p.returncode, p.stdout, p.stderr

SHALLOW = {"llvm/llvm-project": "2024-08-01"}

def clone(repo):
    d = f"{CL}/{repo.replace('/', '__')}"
    if os.path.isdir(f"{d}/.git"): return repo, "exists"
    args = ["git", "clone", "-q", "--filter=tree:0", "--no-checkout", "--single-branch"]
    if repo in SHALLOW: args += [f"--shallow-since={SHALLOW[repo]}"]
    rc, _, err = run(args + [f"https://github.com/{repo}.git", d], timeout=5400)
    return repo, "ok" if rc == 0 else "fail: " + err[-200:]

def show(repo, commit, path):
    d = f"{CL}/{repo.replace('/', '__')}"
    rc, out, err = run(["git", "show", f"{commit}:{path}"], cwd=d, timeout=900)
    return out if rc == 0 else None

def full_sha(repo, ref):
    d = f"{CL}/{repo.replace('/', '__')}"
    rc, out, _ = run(["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd=d)
    return out.strip() if rc == 0 else ""

def commit_meta(repo, sha):
    d = f"{CL}/{repo.replace('/', '__')}"
    rc, out, _ = run(["git", "show", "-s", "--format=%H%x01%aI%x01%cI%x01%s", sha], cwd=d)
    h, ad, cd, s = (out.strip().split("\x01") + ["", "", "", ""])[:4]
    return {"sha": h, "author_date": ad, "committer_date": cd, "subject": s}

def first_parent_landing(repo, sha):
    """Earliest first-parent commit of HEAD that contains sha: the day the change reached the default branch."""
    d = f"{CL}/{repo.replace('/', '__')}"
    rc, out, _ = run(["git", "rev-list", "--first-parent", "--reverse", "--ancestry-path", f"{sha}..HEAD"], cwd=d, timeout=1800)
    rc2, anc, _ = run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=d)
    # if sha itself is on the first-parent chain, it landed on its own commit date
    rc3, fp, _ = run(["git", "rev-list", "--first-parent", "HEAD", "--since=" + commit_meta(repo, sha)["committer_date"][:10]], cwd=d, timeout=1800)
    chain = fp.split()
    if sha in chain: return commit_meta(repo, sha)
    cand = [h for h in out.split() if h in set(chain)]
    return commit_meta(repo, cand[0]) if cand else {}

# ---------------------------------------------------------------- (a) agent files that set families
T = pd.read_csv(f"{PA}/build/treatment_A.csv", dtype=str).fillna("")
I = pd.read_csv(f"{PA}/build/items_A.csv", dtype=str).fillna("")
S = I.merge(T[["repo", "adoption_day"]], on="repo").query("day == adoption_day")
A = S[S.artifact == "agent-instruction file"].copy()

# ---------------------------------------------------------------- (b) refresh candidates
R = pd.read_csv("/home/claude/work/rebuild/coding/registry_refresh_candidates.csv", dtype=str).fillna("")

repos = sorted(set(A.repo) | set(R.target))
print(f"{len(repos)} repositories to clone", flush=True)
with ThreadPoolExecutor(4) as ex:
    for repo, res in ex.map(clone, repos):
        print(f"  clone {repo}: {res}", flush=True)

out = []
for _, r in A.iterrows():
    sha = full_sha(r.repo, r.commit) if r.commit else ""
    note = ""
    if not sha and r.repo == "LizardByte/Sunshine":
        d = f"{CL}/LizardByte__Sunshine"
        # no path filter: a path-limited log would fetch a tree for every commit since June (treeless clone)
        rc, log, _ = run(["git", "log", "--first-parent", "--since=2026-06-20", "--until=2026-06-30", "--format=%H", "HEAD"], cwd=d)
        prev = None
        for h in reversed(log.split()):          # oldest first
            t = show(r.repo, h, r.path) or ""
            if t and t != prev and re.search(r"issue|pull request", t, re.I) and re.search(r"agent|AI", t):
                if prev is not None and not re.search(r"(do not|don't|never)[^.]{0,80}(issue|pull request)", prev, re.I):
                    sha = h; break
            prev = t
        note = "first first-parent commit of June 20 to 30 whose AGENTS.md adds the rule on issues and pull requests"
    text = show(r.repo, sha, r.path) if sha else None
    key = f"{r.id}_v{r.day}"
    if text is not None: open(f"{TX}/{key}.txt", "w").write(text)
    out.append({"key": key, "group": "agent file setting a family", "id": r.id, "repo": r.repo, "path": r.path,
                "commit": sha, "day": r.day, "found": text is not None, "note": note,
                "passage": pl.passage(text) if text else ""})

def find_pr_commit(repo, number, merged_day):
    d = f"{CL}/{repo.replace('/', '__')}"
    pats = [f"(#{number})", f"Merge pull request #{number} ", f"#{number}", f"/pull/{number}"]
    rc, log, _ = run(["git", "log", "--first-parent", "--format=%H%x01%s%x01%b%x1e", "HEAD"], cwd=d, timeout=1800)
    hits = []
    for rec in log.split("\x1e"):
        rec = rec.strip("\n")
        if not rec: continue
        h, s, b = (rec.split("\x01") + ["", ""])[:3]
        txt = s + "\n" + b
        if any(p in txt for p in pats[:2]) or re.search(rf"(\(|\s|^)#{number}(\)|\s|$)", s) or f"/pull/{number}" in b:
            hits.append(h)
    return hits[-1] if hits else ""   # oldest matching first-parent commit

for _, r in R.iterrows():
    repo, kind, num = r.target, r.kind, r.number
    rec = {"key": f"RC_{repo.replace('/', '__')}", "group": "refresh candidate", "id": "", "repo": r.repo, "target": repo,
           "kind": kind, "number": num, "title": r.title, "action": r.action, "commit": "", "files": [], "found": False}
    d = f"{CL}/{repo.replace('/', '__')}"
    if kind == "pull-request" and num:
        h = find_pr_commit(repo, num, r.first_date)
        if h:
            rc, st, _ = run(["git", "show", "--format=", "--name-only", h], cwd=d, timeout=900)
            files = [f for f in st.split("\n") if f.strip()]
            meta = commit_meta(repo, h); rec.update(commit=h, commit_meta=meta)
            texts = []
            for f in files:
                t = show(repo, h, f)
                if t and pl.AI.search(t) and not re.search(r"\.(png|jpg|svg|lock|json)$", f, re.I):
                    texts.append((f, t))
            for f, t in texts:
                open(f"{TX}/{rec['key']}__{f.replace('/', '__')}.txt", "w").write(t)
            rec["files"] = [f for f, _ in texts]; rec["found"] = bool(texts)
            rec["passage"] = "\n\n".join(f"=== {f} ===\n{pl.passage(t)}" for f, t in texts)
    out.append(rec)
    print(f"  {rec['key']}: commit {rec['commit'][:10]} files {rec['files']}", flush=True)

json.dump(out, open(f"{HERE}/texts.json", "w"), indent=1)
print("agent setters found:", sum(o["found"] for o in out if o["group"].startswith("agent")), "of", len(A))
print("refresh candidates with text:", sum(o["found"] for o in out if o["group"] == "refresh candidate"), "of", len(R))

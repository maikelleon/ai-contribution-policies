#!/usr/bin/env python3
"""Accepted-work data for the corrected paper, with the 13 adopters that were missing from the panel.

Builds a data folder (paperA/data_freeze) that run_accepted_work.py reads through ACCEPTED_WORK_DATA, without
writing anything into the 2027 study's folder (rebuild/):
  raw/<slug>/          the 240 panel repositories are not rebuilt; the 13 added repositories get main_commits and
                       reverts (8 new commits-only extractions; 5 links to extractions made on November 10 and 11),
                       an empty pr_heads file, and a stub post.json, so that no pull-request measure is computed
  out/commits, out/author_month, out/prs   links to rebuild/out for the 240 repositories; new files for the 13
  out/panel_repo_month.csv.gz, out/repo_intake_stats.csv   from a copy of panel_build.py run on the whole folder
  coding/original_units.csv   link to the 2027 study's file (read by the robustness row on the earlier sample)
Usage: python3 -I build_data_A.py
"""
import gzip, importlib.util, json, os, re, shutil, subprocess, sys, time
RB = "/home/claude/work/rebuild"
DF = "/home/claude/work/paperA/data_freeze"
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ce", f"{RB}/scripts/clone_extract.py")
ce = importlib.util.module_from_spec(spec); spec.loader.exec_module(ce)

NEW = ["astral-sh/ruff", "astral-sh/uv", "cilium/cilium", "cloudnative-pg/cloudnative-pg", "open-telemetry/opentelemetry-collector",
       "openedx/edx-platform", "torchgeo/torchgeo", "pytorch/pytorch", "astropy/astropy"]
LINKED = ["CleverRaven/Cataclysm-DDA", "flutter/flutter", "qemu/qemu", "kubernetes/kubernetes", "python/cpython", "php/php-src"]

def run(args, cwd=None, timeout=7200):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=timeout)
    return p.returncode, p.stdout, p.stderr

def stub(out, repo, t0, mode, n=None):
    with gzip.open(f"{out}/pr_heads.tsv.gz", "wt") as f: pass
    json.dump({"repo": repo, "ok": True, "t0": t0, "mode": mode, "main_commits": n}, open(f"{out}/status.json", "w"))
    json.dump({"note": "accepted-work paper: commits only; no pull-request data are built"}, open(f"{out}/post.json", "w"))

for repo in NEW:
    slug = repo.replace("/", "__"); d, out = f"{DF}/clones/{slug}", f"{DF}/raw/{slug}"
    os.makedirs(out, exist_ok=True)
    if os.path.exists(f"{out}/status.json"): print("skip", repo); continue
    t0 = time.time()
    run(["git", "fetch", "-q", "origin"], cwd=d)               # clones of November 30; bring them to now
    rc, logtxt, err = run(["git", "log", "HEAD", f"--format={ce.LOG_FMT}"], cwd=d)
    recs = [x.strip("\n") for x in logtxt.split(ce.END) if x.strip("\n")]
    with gzip.open(f"{out}/main_commits.tsv.gz", "wt") as f:
        for x in recs:
            p = x.split(ce.SEP)
            f.write("\t".join(v.replace("\t", " ").replace("\n", " ") for v in p) + "\n")
    rc, rv, _ = run(["git", "log", "HEAD", "--grep=This reverts commit", "--format=%H%x01%aI%x01%b%x1e"], cwd=d)
    with gzip.open(f"{out}/reverts.tsv.gz", "wt") as f:
        for x in rv.split(ce.END):
            x = x.strip("\n")
            if not x: continue
            h, ad, body = (x.split(ce.SEP) + ["", ""])[:3]
            m = re.search(r"This reverts commit ([0-9a-f]{7,40})", body)
            f.write(f"{h}\t{ad}\t{m.group(1) if m else ''}\n")
    stub(out, repo, t0, "commits_only_paperA", len(recs))
    print(f"extracted {repo}: {len(recs)} commits", flush=True)

for repo in LINKED:
    slug = repo.replace("/", "__"); src, out = f"{RB}/raw/{slug}", f"{DF}/raw/{slug}"
    os.makedirs(out, exist_ok=True)
    for f in ("main_commits.tsv.gz", "reverts.tsv.gz"):
        if os.path.exists(f"{src}/{f}") and not os.path.exists(f"{out}/{f}"): os.symlink(f"{src}/{f}", f"{out}/{f}")
    st = json.load(open(f"{src}/status.json"))
    stub(out, repo, st.get("t0"), "linked_" + str(st.get("mode")), st.get("main_commits"))
    print(f"linked {repo}: extraction of {time.strftime('%Y-%m-%d', time.gmtime(st['t0']))}", flush=True)

# links to the 2027 study's measures for the 240 panel repositories
for sub in ("commits", "author_month", "prs"):
    os.makedirs(f"{DF}/out/{sub}", exist_ok=True)
    for f in os.listdir(f"{RB}/out/{sub}"):
        dst = f"{DF}/out/{sub}/{f}"
        if not os.path.exists(dst): os.symlink(f"{RB}/out/{sub}/{f}", dst)
os.makedirs(f"{DF}/coding", exist_ok=True)
if not os.path.exists(f"{DF}/coding/original_units.csv"): os.symlink(f"{RB}/coding/original_units.csv", f"{DF}/coding/original_units.csv")

# copies of measures_build.py and panel_build.py that read and write the data folder only
for name in ("measures_build.py", "panel_build.py"):
    s = open(f"{RB}/scripts/{name}").read()
    s = s.replace('ROOT = "/home/claude/work/rebuild"', f'ROOT = "{DF}"').replace('OUT = "/home/claude/work/rebuild/out"', f'OUT = "{DF}/out"')
    assert DF in s, name
    open(f"{HERE}/{name.replace('.py', '_A.py')}", "w").write(s)
slugs = [r.replace("/", "__") for r in NEW + LINKED]
rc, o, e = run([sys.executable, "-I", f"{HERE}/measures_build_A.py"] + slugs, timeout=10800)
print(o[-3000:], e[-2000:], flush=True)

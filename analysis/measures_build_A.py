#!/usr/bin/env python3
"""Rebuild step 3: pull-request and commit measures from the git extracts (no GitHub API needed).

Per repository (raw/<slug>/) it writes
  out/prs/<slug>.csv.gz        one row per pull request (number, author, estimated creation date, merge detection,
                               AI signatures, disclosure trailers, first-time flags)
  out/commits/<slug>.csv.gz    one row per main-branch commit since 2019 (author, AI signatures, PR link, reverts)
  out/author_month/<slug>.csv.gz  author x month activity (commits, PRs opened, PRs merged)
and out/build_log.csv with per-repository diagnostics. Monthly panels are built by panel_build.py.

Measurement rules (documented in the method section and the analysis plan):
  * PR creation date: PR numbers are assigned in creation order, so creation dates are monotone in the number.
    Each head commit's committer date is a noisy reading (later if the PR was updated, earlier if the branch was
    stale). The estimate is a centred rolling median of those readings over 15 neighbouring PRs, made monotone by
    isotonic regression, then capped by the merge date. Validated against search-API counts (validate_api.py).
  * Merged: head commit reachable from the main branch; a "Merge pull request #N" commit; a squash commit whose
    subject ends in "(#N)"; a "PR-URL:" or "Pull Request resolved:" trailer naming PR N; bors/homu "Merge #N" or
    "Auto merge of #N"; or a main-branch commit with the head commit's author email, author date and subject
    (rebase or cherry-pick). Merge date is the committer date of the commit that brought the change into main.
  * AI signatures are tool identities, not words: agent accounts as authors, AI tool co-author trailers, and
    disclosure trailers (Assisted-by, Generated-by, AI-assisted-by). Review-bot suggestion co-authors are kept apart.
"""
import csv, gzip, json, os, re, sys
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np

ROOT = "/home/claude/work/paperA/data_freeze"
RAW, OUT = f"{ROOT}/raw", f"{ROOT}/out"
FREEZE = datetime(2026, 11, 10, tzinfo=timezone.utc)  # fallback cap when a clone's status.json records no extraction time
MIN_DATE = datetime(2005, 1, 1, tzinfo=timezone.utc)

# ---------------------------------------------------------------- identities
AUTOMATION = re.compile(
    r"dependabot|renovate|github-actions|pre-commit-ci|greenkeeper|snyk-bot|imgbot|allcontributors|weblate|"
    r"transifex|crowdin|mergify|pyup|whitesource|mend-bolt|depfu|scala-steward|deepsource-autofix|"
    r"restyled|autofix-ci|stale\[bot\]|release-please|semantic-release|changeset|dependabot-preview|"
    r"red-hat-konflux|lingohub|localazy|tolgee|step-security-bot|copybara|google-oss-bot|"
    r"homebrew-test-bot|brewtestbot|k8s-ci-robot|openshift-bot|bors\b|bors\[bot\]|kodiakhq|"
    r"octo-sts|nixpkgs-merge-bot|r-ryantm|grafanabot|ansibullbot|tensorflower|pytorchbot|"
    r"facebook-github-bot|meta-codesync|copilot-pull-request-reviewer", re.I)
# agent accounts and agent identities (an AI agent authored the commit or opened the PR)
AGENT_RULES = [
    ("copilot_agent", re.compile(r"copilot-swe-agent|198982749\+copilot@", re.I)),
    ("copilot_agent", re.compile(r"^copilot <223556219\+copilot@", re.I)),
    ("devin", re.compile(r"devin-ai-integration", re.I)),
    ("claude", re.compile(r"claude\[bot\]|^claude( code)? <noreply@anthropic\.com>|^claude <.*anthropic", re.I)),
    ("jules", re.compile(r"google-labs-jules", re.I)),
    ("cursor", re.compile(r"cursoragent@cursor\.com|cursor agent", re.I)),
    ("codex", re.compile(r"chatgpt-codex-connector|^(openai )?codex <.*openai\.com>", re.I)),
    ("openhands", re.compile(r"openhands|all-hands\.dev", re.I)),
    ("aider", re.compile(r"\(aider\) <", re.I)),
    ("amazon_q", re.compile(r"amazon-q-developer|amazon q developer", re.I)),
    ("other_agent", re.compile(r"sweep-ai|sweep\[bot\]|codegen-sh|coderabbitai\[bot\]|codeflash-ai|"
                               r"factory-droid|'s droid <|\.agent@|multica-agent|taliesin-ai|bot@taliesin|"
                               r"gemini-cli|qwen-code|kiro-agent|cosine-|tembo|ellipsis-dev|"
                               r"documentation agent <", re.I)),
]
# co-author trailer tools
COAUTH_RULES = [
    ("review_suggestion", re.compile(r"175728472\+copilot@|copilot autofix|copilot@github\.com|coderabbitai|"
                                     r"cubic-dev-ai|gemini-code-assist|sourcery-ai|ellipsis-dev|"
                                     r"github-advanced-security|github-code-quality|qodo|korbit|greptile", re.I)),
    ("claude", re.compile(r"anthropic\.com|claude\[bot\]|^claude\b", re.I)),
    ("copilot_agent", re.compile(r"198982749\+copilot@|223556219\+copilot@|copilot-swe-agent", re.I)),
    ("cursor", re.compile(r"cursoragent@cursor\.com|@cursor\.sh|^cursor\b", re.I)),
    ("codex", re.compile(r"openai\.com|^codex\b|chatgpt", re.I)),
    ("devin", re.compile(r"devin-ai-integration|^devin ai\b", re.I)),
    ("jules", re.compile(r"google-labs-jules|^jules <.*google", re.I)),
    ("gemini", re.compile(r"^gemini\b|gemini-cli", re.I)),
    ("aider", re.compile(r"aider\.chat|^aider\b", re.I)),
    ("other_llm", re.compile(r"deepseek\.com|qwen|moonshot|kimi|mistral\.ai|x\.ai|grok|codeflash-ai|"
                             r"medulla@|taliesin|multica-agent|documentation agent|^ai$|^ai <|openhands|"
                             r"amazon-q|kiro|windsurf|codeium|cline\b|roo ?code|junie|augment|opencode|goose <", re.I)),
]

def ident_key(name, email):
    e = (email or "").strip().strip("<>").lower()
    m = re.match(r"^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$", e)
    if m: return "gh:" + m.group(1)
    if e and "@" in e and not e.startswith("noreply@") and e not in ("none@none", "unknown@unknown"):
        return e
    return "name:" + (name or "").strip().lower()

def agent_of(name, email):
    s = f"{name} <{(email or '').strip('<>')}>"
    for tool, rx in AGENT_RULES:
        if rx.search(s): return tool
    return ""

def is_automation(name, email):
    s = f"{name} {email}"
    if agent_of(name, email): return False
    return bool(AUTOMATION.search(s)) or bool(re.search(r"\[bot\]", s, re.I))

def coauth_tools(field):
    ai, review, human = set(), set(), 0
    for v in (field or "").split("\x1f"):
        v = v.strip()
        if not v: continue
        hit = ""
        for tool, rx in COAUTH_RULES:
            if rx.search(v):
                hit = tool; break
        if hit == "review_suggestion": review.add(hit)
        elif hit: ai.add(hit)
        else: human += 1
    return ai, review, human

def parse_dt(s):
    try:
        d = datetime.fromisoformat(s.strip())
        if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except Exception:
        return None

def pava(y):
    """Isotonic (non-decreasing) least-squares fit."""
    vals, wts, lens = [], [], []
    for v in y:
        vals.append(float(v)); wts.append(1.0); lens.append(1)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            w = wts[-2] + wts[-1]
            v2 = (vals[-2] * wts[-2] + vals[-1] * wts[-1]) / w
            l = lens[-2] + lens[-1]
            vals[-2:] = [v2]; wts[-2:] = [w]; lens[-2:] = [l]
    out = []
    for v, l in zip(vals, lens): out += [v] * l
    return np.array(out)

PR_SUBJ = [re.compile(r"^Merge pull request #(\d+)\b"), re.compile(r"\(#(\d+)\)\s*$"),
           re.compile(r"^Merge #(\d+)\b"), re.compile(r"^Auto merge of #(\d+)\b"),
           re.compile(r"^Merged PR #?(\d+)\b"), re.compile(r"^\[?PR #(\d+)\]?")]

def build(slug):
    d = f"{RAW}/{slug}"
    st = json.load(open(f"{d}/status.json"))
    cap = datetime.fromtimestamp(st["t0"], tz=timezone.utc) if st.get("t0") else FREEZE   # extraction time of this clone
    repo = st["repo"]
    url_rx = re.compile(r"github\.com/" + re.escape(repo) + r"/pull/(\d+)", re.I)
    # ---- main commits
    commits = []
    sha_idx, rebase_idx = {}, {}
    with gzip.open(f"{d}/main_commits.tsv.gz", "rt", errors="replace") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 12: continue
            sha, par, an, ae, ad, cd, subj, co, asb, gen, prr, prurl = p[:12]
            cdt, adt = parse_dt(cd), parse_dt(ad)
            if cdt is None: continue
            commits.append([sha, par, an, ae, adt, cdt, subj, co, asb, gen, prr, prurl])
    commits.reverse()  # oldest first (git log printed newest first)
    for i, c in enumerate(commits):
        sha_idx[c[0]] = i
        rebase_idx.setdefault((c[3].lower(), c[4].isoformat() if c[4] else "", c[6]), i)
    # merge commits whose second parent is a PR head -> date the head entered main
    entered = {}
    for c in commits:
        ps = c[1].split()
        for q in ps[1:]:
            entered.setdefault(q, c[5])
    # PR links from main commits
    pr_link = {}
    for i, c in enumerate(commits):
        n = None
        for rx in PR_SUBJ:
            m = rx.search(c[6])
            if m: n = int(m.group(1)); break
        if n is None:
            m = url_rx.search(c[10] + " " + c[11])
            if m: n = int(m.group(1))
        if n is not None:
            pr_link.setdefault(n, i)
            c.append(n)
        else:
            c.append(None)
    # reverts
    reverted_by = {}
    if os.path.exists(f"{d}/reverts.tsv.gz"):
        with gzip.open(f"{d}/reverts.tsv.gz", "rt", errors="replace") as f:
            for line in f:
                p = line.rstrip("\n").split("\t")
                if len(p) >= 3:
                    for r in p[2].split():
                        reverted_by.setdefault(r, (p[0], parse_dt(p[1])))
    revert_shas = set(v[0] for v in reverted_by.values())
    # ---- PR heads and trailers
    trailers = {}
    if os.path.exists(f"{d}/pr_trailers.tsv.gz"):
        with gzip.open(f"{d}/pr_trailers.tsv.gz", "rt", errors="replace") as f:
            for line in f:
                p = line.rstrip("\n").split("\t")
                if len(p) >= 5: trailers[p[0]] = p
    prs = []
    with gzip.open(f"{d}/pr_heads.tsv.gz", "rt", errors="replace") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 10: continue
            try: num = int(p[0])
            except ValueError: continue
            sha, an, ae, ad, cd, subj, in_main = p[1], p[2], p[3].strip("<>"), p[4], p[5], p[6], p[9].strip()
            prs.append({"num": num, "sha": sha, "an": an, "ae": ae, "adt": parse_dt(ad), "cdt": parse_dt(cd),
                        "subj": subj, "in_main": in_main == "1"})
    prs.sort(key=lambda r: r["num"])
    # ---- creation-date estimate
    if prs:
        ts = np.array([min(max((r["cdt"] or cap), MIN_DATE), cap).timestamp() for r in prs])
        n = len(ts); w = 7
        med = np.array([np.median(ts[max(0, i - w):min(n, i + w + 1)]) for i in range(n)])
        fit = pava(med)
    # ---- merge detection
    for k, r in enumerate(prs):
        method, mdate, msha = "", None, ""
        if r["in_main"] and r["sha"] in sha_idx:
            c = commits[sha_idx[r["sha"]]]
            mdate = entered.get(r["sha"], c[5]); method = "head_in_main"; msha = r["sha"]
        elif r["in_main"]:
            mdate = entered.get(r["sha"]); method = "head_in_main"; msha = r["sha"]
        if not method and r["num"] in pr_link:
            c = commits[pr_link[r["num"]]]
            mdate, msha = c[5], c[0]
            method = "merge_commit" if c[6].startswith("Merge pull request") else "squash_or_trailer"
        if not method and r["adt"] is not None:
            key = (r["ae"].lower(), r["adt"].isoformat(), r["subj"])
            if key in rebase_idx:
                c = commits[rebase_idx[key]]; mdate, msha, method = c[5], c[0], "rebase_match"
        r["merged"] = bool(method); r["method"] = method; r["mdate"] = mdate; r["msha"] = msha
        est = datetime.fromtimestamp(fit[k], tz=timezone.utc)
        if mdate is not None and est > mdate: est = mdate
        r["created"] = est
    # ---- identities and AI signatures
    first_pr = {}
    for r in prs:
        r["key"] = ident_key(r["an"], r["ae"])
        r["agent"] = agent_of(r["an"], r["ae"])
        r["auto"] = is_automation(r["an"], r["ae"])
        t = trailers.get(r["sha"])
        co, asb, gen, aias = (t[1], t[2], t[3], t[4]) if t else ("", "", "", "")
        ai, rev, hum = coauth_tools(co)
        r["coai"] = ";".join(sorted(ai)); r["corev"] = int(bool(rev)); r["cohum"] = hum
        r["disc"] = int(bool(asb.strip() or gen.strip() or aias.strip()))
        r["disc_kind"] = ";".join(k for k, v in (("assisted", asb), ("generated", gen), ("ai_assisted", aias)) if v.strip())
    # first PR per author (by estimated creation)
    for r in sorted(prs, key=lambda r: (r["created"], r["num"])):
        if r["auto"] or r["agent"]: continue
        if r["key"] not in first_pr: first_pr[r["key"]] = r["num"]
    # first accepted commit per author
    first_commit = {}
    for c in commits:
        if len(c[1].split()) > 1: continue
        k = ident_key(c[2], c[3])
        if k not in first_commit: first_commit[k] = c[5]
    # ---- write PRs
    os.makedirs(f"{OUT}/prs", exist_ok=True); os.makedirs(f"{OUT}/commits", exist_ok=True)
    os.makedirs(f"{OUT}/author_month", exist_ok=True)
    am = defaultdict(lambda: [0, 0, 0])
    with gzip.open(f"{OUT}/prs/{slug}.csv.gz", "wt", newline="") as g:
        w = csv.writer(g)
        w.writerow(["repo", "num", "created", "head_cdate", "author_key", "agent", "automation", "coauthor_ai",
                    "coauthor_review", "coauthor_human", "disclosure", "disclosure_kind", "merged", "merge_method",
                    "merge_date", "ttm_days", "first_pr", "prior_accepted_commit"])
        for r in prs:
            ttm = (r["mdate"] - r["created"]).total_seconds() / 86400 if r["mdate"] else ""
            prior = int(r["key"] in first_commit and first_commit[r["key"]] < r["created"])
            w.writerow([repo, r["num"], r["created"].isoformat()[:19], (r["cdt"] or cap).isoformat()[:19],
                        r["key"], r["agent"], int(r["auto"]), r["coai"], r["corev"], r["cohum"], r["disc"],
                        r["disc_kind"], int(r["merged"]), r["method"],
                        r["mdate"].isoformat()[:19] if r["mdate"] else "", f"{ttm:.3f}" if ttm != "" else "",
                        int(first_pr.get(r["key"]) == r["num"]), prior])
            if not r["auto"]:
                mo = r["created"].strftime("%Y-%m")
                am[(r["key"], mo)][1] += 1
                if r["merged"]: am[(r["key"], mo)][2] += 1
    # ---- write commits (2019+)
    with gzip.open(f"{OUT}/commits/{slug}.csv.gz", "wt", newline="") as g:
        w = csv.writer(g)
        w.writerow(["repo", "sha", "cdate", "adate", "author_key", "is_merge", "agent", "automation", "coauthor_ai",
                    "coauthor_review", "disclosure", "pr", "is_revert", "reverted_within_90d", "first_commit"])
        for c in commits:
            if c[5].year < 2019: continue
            ismerge = int(len(c[1].split()) > 1)
            k = ident_key(c[2], c[3])
            ai, rev, hum = coauth_tools(c[7])
            disc = int(bool(c[8].strip() or c[9].strip()))
            rv = reverted_by.get(c[0])
            rv90 = int(bool(rv and rv[1] and (rv[1] - c[5]).days <= 90))
            auto = int(is_automation(c[2], c[3]))
            w.writerow([repo, c[0], c[5].isoformat()[:19], c[4].isoformat()[:19] if c[4] else "", k, ismerge,
                        agent_of(c[2], c[3]), auto, ";".join(sorted(ai)), int(bool(rev)), disc,
                        c[12] if c[12] is not None else "", int(c[0] in revert_shas), rv90,
                        int(first_commit.get(k) == c[5] and not ismerge)])
            if not ismerge and not auto:
                am[(k, c[5].strftime("%Y-%m"))][0] += 1
    with gzip.open(f"{OUT}/author_month/{slug}.csv.gz", "wt", newline="") as g:
        w = csv.writer(g); w.writerow(["repo", "author_key", "month", "commits", "prs_opened", "prs_merged"])
        for (k, mo), v in sorted(am.items()):
            if mo >= "2019-01": w.writerow([repo, k, mo] + v)
    meth = defaultdict(int)
    for r in prs: meth[r["method"] or "unmerged"] += 1
    return {"slug": slug, "repo": repo, "main_commits": len(commits), "prs": len(prs), **{f"m_{k}": v for k, v in meth.items()},
            "agent_prs": sum(1 for r in prs if r["agent"]), "auto_prs": sum(1 for r in prs if r["auto"]),
            "disc_prs": sum(r["disc"] for r in prs), "coai_prs": sum(1 for r in prs if r["coai"])}

if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(os.listdir(RAW))
    logs = []
    for s in slugs:
        stf = f"{RAW}/{s}/status.json"
        if not os.path.exists(stf) or not json.load(open(stf)).get("ok"):
            continue
        if not os.path.exists(f"{RAW}/{s}/post.json"):
            print("no post-processing yet:", s, flush=True); continue
        try:
            info = build(s); logs.append(info)
            print(json.dumps(info), flush=True)
        except Exception as e:
            import traceback; traceback.print_exc()
            print("FAILED", s, repr(e), flush=True)
    keys = sorted(set(k for l in logs for k in l))
    if len(sys.argv) == 1:
        with open(f"{OUT}/build_log.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(logs)

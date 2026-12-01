#!/usr/bin/env python3
"""Treatment table for the accepted-work study (treatment side only; no outcome data is read).

Inputs (read-only, shared registry):
  coding/packet/items_v1_frozen.jsonl   every candidate artifact with its introducing commit
  --codes (default coding/coder1_codes.csv)   item codes; after adjudication, the adjudicated item codes
  coding/date_corrections.csv           the day each rule reached the default branch (first-parent history); for
                                        agent-instruction files, the first version that states a rule
  coding/onset_final.csv                first pull request or issue that introduced the rule (onset)
  coding/freeze_A4/                     the December 2026 freeze (Amendment 4 of the 2027 plan): new_items.jsonl (registry
                                        refresh candidates and comparison projects with a policy), coder1_codes_freeze.csv
                                        (first codes of the new items, and agent files recoded at their adoption-day
                                        version), date_corrections_A4.csv (dates and commits of first rule-stating versions)
Outputs (in --out, default ../build):
  treatment_A.csv     one row per repository: adoption day and month, family, content of the first rule, onset
  items_A.csv         one row per rule-stating artifact with both dates (registry table of the paper)
  treatment_A.json    counts used in the text (families, years, date changes, pending items)

Dating rule: an artifact is dated on the day on which the default branch first contained the rule. Family is the
content of the rule or rules that arrived on the adoption day: ban (contributions made with generative AI are refused,
with or without narrow exceptions), conditional with mandatory disclosure, conditional without mandatory disclosure.
Rules kept in an organization-level governance repository are assigned to the code repositories they govern.
Usage: python3 -I build_treatment.py [--codes FILE] [--out DIR]
"""
import argparse, collections, csv, hashlib, json, os

ROOT = "/home/claude/work/rebuild"
HERE = os.path.dirname(os.path.abspath(__file__))
GOVERNS = {  # organization-level policy repository -> governed code repositories
    "astral-sh/.github": ["astral-sh/ruff", "astral-sh/uv"], "cilium/community": ["cilium/cilium"],
    "cloudnative-pg/governance": ["cloudnative-pg/cloudnative-pg"], "kubernetes/community": ["kubernetes/kubernetes"],
    "open-telemetry/community": ["open-telemetry/opentelemetry-collector"], "openedx/.github": ["openedx/edx-platform"],
    "torchgeo/governance": ["torchgeo/torchgeo"], "python/devguide": ["python/cpython"], "servo/book": ["servo/servo"],
    "bevyengine/bevy-website": ["bevyengine/bevy"], "home-assistant/developers.home-assistant": ["home-assistant/core"],
    "astropy/astropy-project": ["astropy/astropy"],
}
FREEZE = f"{ROOT}/coding/freeze_A4"
ROLES = ("primary", "secondary", "restatement")
ARTIFACT = {"text": "policy text", "template": "template", "agent": "agent-instruction file"}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--codes", default=f"{ROOT}/coding/coder1_codes.csv")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "build"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    items = {}
    for line in open(f"{ROOT}/coding/packet/items_v1_frozen.jsonl"):
        it = json.loads(line); items[it["id"]] = it
    if os.path.exists(f"{FREEZE}/new_items.jsonl"):
        for line in open(f"{FREEZE}/new_items.jsonl"):
            it = json.loads(line); items[it["id"]] = it
    codes = {r["id"]: r for r in csv.DictReader(open(args.codes))}
    first_coder = os.path.abspath(args.codes) == os.path.abspath(f"{ROOT}/coding/coder1_codes.csv")
    if os.path.exists(f"{FREEZE}/coder1_codes_freeze.csv"):
        for r in csv.DictReader(open(f"{FREEZE}/coder1_codes_freeze.csv")):
            if first_coder or r["id"] not in codes:     # adjudicated codes, when given, already hold every item
                codes[r["id"]] = r
    corr = {r["id"]: r for r in csv.DictReader(open(f"{ROOT}/coding/date_corrections.csv"))}
    commit_fix = {}
    if os.path.exists(f"{FREEZE}/date_corrections_A4.csv"):
        for r in csv.DictReader(open(f"{FREEZE}/date_corrections_A4.csv")):
            k = dict(corr.get(r["id"], {"id": r["id"], "later_versions": ""}))
            k.update(new_date=r["new_date"], basis=r["basis"]); corr[r["id"]] = k
            commit_fix[r["id"]] = r["commit"]
    onset = {r["repo"]: r for r in csv.DictReader(open(f"{ROOT}/coding/onset_final.csv"))}
    clean = "clean_core" in next(iter(codes.values()))          # present in adjudicated item codes only

    rows, undated = [], []
    for i, c in codes.items():
        if c["policy_relevant"] != "1" or c["role"] not in ROLES: continue
        it = items[i]; k = corr.get(i)
        day = (k["new_date"] if k else "") or it["date"]
        if not day: undated.append(i); continue
        cm = commit_fix.get(i, "")
        rows.append({"id": i, "repo": it["repo"], "path": it["path"], "commit": cm[:10] if cm else it["commit"],
                     "url": f"https://github.com/{it['repo']}/blob/{cm}/{it['path']}" if cm else it["url"],
                     "artifact": ARTIFACT.get(it["locus_stated"], it["locus_stated"]),
                     "commit_day": it["date"], "day": day, "basis": k["basis"] if k else "commit day (no correction row)",
                     "pending": int(bool(k) and k["basis"].startswith("pending")),
                     "later_versions": k["later_versions"] if k else "",
                     "deontic": c["deontic"], "disclosure": c["disclosure"], "sanction": c["sanction"],
                     "accountability": c["accountability"], "autonomous_ban": c["autonomous_ban"],
                     "scope_beyond_code": c["scope_beyond_code"], "record": c["record"], "rationale": c["rationale"],
                     "statement": c["statement"], "clean_core": c.get("clean_core", "")})
    by = collections.defaultdict(list)
    for r in rows:
        for t in GOVERNS.get(r["repo"], [r["repo"]]):
            by[t].append({**r, "inherited": int(r["repo"] in GOVERNS)})

    out = []
    for repo, lst in sorted(by.items()):
        lst.sort(key=lambda x: (x["day"], x["id"]))
        f0 = lst[0]; same = [x for x in lst if x["day"] == f0["day"]]
        if any(x["deontic"] in ("P0", "P1") for x in same): deon = "ban"
        elif any(x["deontic"] == "closed_intake" for x in same): deon = "closed_intake"
        elif all(x["deontic"] == "offrepo" for x in same): deon = "offrepo"
        else: deon = "conditional"
        if any(x["disclosure"] in ("required", "attestation") for x in same): disc = "mandatory"
        elif any(x["disclosure"] == "requested" for x in same): disc = "requested"
        elif any(x["disclosure"] == "prohibited_attribution" for x in same): disc = "attribution forbidden"
        else: disc = "none"
        family = ("ban" if deon == "ban" else "conditional, mandatory disclosure" if (deon == "conditional" and disc == "mandatory")
                  else "conditional, other" if deon == "conditional" else deon)
        first = lambda cond: next((x["day"] for x in lst if cond(x)), "")
        o = onset.get(repo, {})
        od = o.get("onset_date", "") if o else ""
        out.append({"repo": repo, "adoption_day": f0["day"], "adoption_month": f0["day"][:7], "first_id": f0["id"],
                    "commit_day": min(x["commit_day"] for x in same if x["commit_day"]) if any(x["commit_day"] for x in same) else "",
                    "n_artifacts": len(lst), "family": family, "deontic": deon, "disclosure": disc,
                    "exceptions": int(deon == "ban" and not any(x["deontic"] == "P0" for x in same)),
                    "sanction": int(any(x["sanction"] == "1" for x in same)),
                    "human_accountability": int(any(x["accountability"] == "1" for x in same)),
                    "autonomous_ban": int(any(x["autonomous_ban"] == "1" for x in same)),
                    "beyond_code": int(any(x["scope_beyond_code"] == "1" for x in same)),
                    "with_template_or_trailer": int(any(("template" in x["record"]) or ("trailer" in x["record"]) for x in same)),
                    "first_artifact": "+".join(sorted(set(x["artifact"] for x in same))),
                    "first_ban_day": first(lambda x: x["deontic"] in ("P0", "P1")),
                    "first_mandatory_day": first(lambda x: x["disclosure"] in ("required", "attestation")),
                    "content_changed_later": int(any(x["day"] > f0["day"] and
                                                     ((x["deontic"] in ("P0", "P1")) != (deon == "ban") or
                                                      (x["disclosure"] in ("required", "attestation")) != (disc == "mandatory"))
                                                     for x in lst) or any(x["later_versions"] for x in same)),
                    "onset_day": od if (od and od < f0["day"]) else "",
                    "inherited": int(all(x["inherited"] for x in same)),
                    "date_pending": int(any(x["pending"] for x in same)),
                    "clean_core": ("" if not clean else str(int(all(x["clean_core"] == "1" for x in same))))})
    cols = list(out[0].keys())
    with open(os.path.join(args.out, "treatment_A.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)
    icol = ["id", "repo", "path", "artifact", "commit", "commit_day", "day", "basis", "later_versions", "deontic", "disclosure",
            "sanction", "accountability", "url"]
    with open(os.path.join(args.out, "items_A.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=icol, extrasaction="ignore"); w.writeheader()
        w.writerows(sorted(rows, key=lambda x: (x["day"], x["repo"], x["id"])))

    dd = [(r["day"], r["commit_day"]) for r in rows if r["commit_day"]]
    lag = [(int(a[:4]) * 372 + int(a[5:7]) * 31 + int(a[8:10])) - (int(b[:4]) * 372 + int(b[5:7]) * 31 + int(b[8:10])) for a, b in dd]
    info = {"codes_file": os.path.abspath(args.codes), "codes_sha256": sha(args.codes), "adjudicated": clean,
            "items_rule_stating": len(rows), "items_without_any_date": undated,
            "items_day_changed": sum(1 for a, b in dd if a != b), "items_month_changed": sum(1 for a, b in dd if a[:7] != b[:7]),
            "items_moved_30_days_or_more": sum(1 for v in lag if v >= 30),
            "items_date_pending": [r["id"] for r in rows if r["pending"]],
            "repos": len(out), "family": dict(collections.Counter(o["family"] for o in out)),
            "adoption_year": dict(sorted(collections.Counter(o["adoption_day"][:4] for o in out).items())),
            "repos_month_changed": sum(1 for o in out if o["commit_day"] and o["commit_day"][:7] != o["adoption_month"]),
            "repos_with_onset_before_adoption": sum(1 for o in out if o["onset_day"]),
            "repos_inherited": sum(o["inherited"] for o in out),
            "repos_content_changed_later": sum(o["content_changed_later"] for o in out),
            "first_and_last_adoption": [min(o["adoption_day"] for o in out), max(o["adoption_day"] for o in out)]}
    json.dump(info, open(os.path.join(args.out, "treatment_A.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()

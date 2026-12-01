#!/usr/bin/env python3
"""Rebuild step 4: repository-month panel from out/prs, out/commits (measures_build.py).

Submission side (pull requests by estimated creation month, automation accounts excluded), 2022-01 onward:
  pr_all, pr_human, pr_agent, pr_ai (agent-authored, AI tool co-author trailer, or disclosure trailer),
  pr_coai, pr_disc, pr_review_sugg, merged30 (share merged within 30 days), merged30_human, ttm_med_human (days),
  merged14_human, merged60_human (acceptance-window robustness),
  first_sub (first PR by a human identity), first_sub_new (and no earlier accepted commit),
  first_sub_merged30 (share of first PRs merged within 30 days),
  first_sub_return6 (share of first-time human submitters who open another pull request within 183 days)
  core / peripheral split of human pull requests (R2.3): an author is core in month m if he or she had at least 10
  accepted commits in the repository in months m-12..m-1; pr_human_core, pr_human_periph, merged30_human_core,
  merged30_human_periph, ttm_med_human_core, ttm_med_human_periph
Accepted side (non-merge main-branch commits by committer month, automation excluded), 2019-01 onward:
  commits, authors, newcomers, ai_commits, disc_commits, agent_commits, reverts, reverted90,
  core_authors (authors with at least 10 accepted commits in the 12 months ending in the month; maintainer capacity)
Months whose follow-up (14, 30, 60 or 183 days) runs past the extraction date get missing values for that measure.
Usage: python3 -I panel_build.py <extraction date> [last month]; the last month defaults to the last month whose pull
requests all have 30 days of follow-up at the extraction date (January 2027 for an extraction on March 3, 2027).
Outputs: out/panel_repo_month.csv.gz; out/repo_intake_stats.csv (merge detectability, automation dominance)
"""
import glob, os, sys
import numpy as np, pandas as pd
OUT = "/home/claude/work/paperA/data_freeze/out"
FREEZE = pd.Timestamp(sys.argv[1] if len(sys.argv) > 1 else "2026-11-10")
def last_month(freeze, days=30):
    """Last month whose pull requests all have `days` of follow-up at the extraction date (October 2026 for a
    December 1, 2026 extraction; January 2027 for March 3, 2027)."""
    p = freeze.to_period("M")
    while p.end_time + pd.Timedelta(days=days) > freeze: p -= 1
    return str(p)
LAST = sys.argv[2] if len(sys.argv) > 2 else last_month(FREEZE)
CORE_MIN = 10

def month_range(a, b):
    return [p.strftime("%Y-%m") for p in pd.period_range(a, b, freq="M")]
MONTHS = month_range("2019-01", LAST); MI = {m: i for i, m in enumerate(MONTHS)}

def censored(index, days):
    return [m for m in index if (pd.Period(m, "M").end_time + pd.Timedelta(days=days)) > FREEZE]

rows = []; stats = []
for f in sorted(glob.glob(f"{OUT}/prs/*.csv.gz")):
    slug = os.path.basename(f)[:-7]
    p = pd.read_csv(f, dtype={"agent": str, "coauthor_ai": str, "disclosure_kind": str, "merge_method": str},
                    keep_default_na=False, na_values=[""])
    c = pd.read_csv(f"{OUT}/commits/{slug}.csv.gz", dtype={"agent": str, "coauthor_ai": str, "pr": str},
                    keep_default_na=False, na_values=[""])
    repo = (p["repo"].iloc[0] if len(p) else (c["repo"].iloc[0] if len(c) else slug.replace("__", "/", 1)))
    # ---- automation dominance (before automation is dropped): largest single automation identity's share of
    #      non-merge default-branch commits in 2024-2025
    auto_top = np.nan
    if len(c):
        cc = c[(c["is_merge"] == 0) & (c["cdate"] >= "2024-01") & (c["cdate"] < "2026-01")]
        if len(cc):
            a = cc[cc["automation"] == 1].groupby("author_key").size()
            auto_top = float(a.max() / len(cc)) if len(a) else 0.0
    # ---- accepted side: author x month commit counts (for maintainer capacity and core status)
    if len(c):
        c["cdate"] = pd.to_datetime(c["cdate"])
        c = c[(c["is_merge"] == 0) & (c["automation"] == 0)].copy()
        c["mo"] = c["cdate"].dt.strftime("%Y-%m")
    authors = sorted(set(c["author_key"])) if len(c) else []
    aidx = {a: i for i, a in enumerate(authors)}
    A = np.zeros((len(authors), len(MONTHS)), np.int32)
    if len(c):
        g = c[c["mo"].isin(MI)].groupby(["author_key", "mo"]).size()
        for (a, mo), n in g.items(): A[aidx[a], MI[mo]] = n
    cum = np.concatenate([np.zeros((len(authors), 1), np.int64), np.cumsum(A, axis=1)], axis=1)
    def window_sum(lo, hi):            # commits in months lo..hi (indices, inclusive) per author
        lo = max(lo, 0); return cum[:, hi + 1] - cum[:, lo] if hi >= lo else np.zeros(len(authors), np.int64)
    core_authors = np.array([int((window_sum(t - 11, t) >= CORE_MIN).sum()) for t in range(len(MONTHS))])
    # ---- PR side
    pm = pd.DataFrame(index=month_range("2022-01", LAST))
    if len(p):
        p["created"] = pd.to_datetime(p["created"]); p["merge_date"] = pd.to_datetime(p["merge_date"])
        p = p[p["automation"] == 0].copy()
        p["mo"] = p["created"].dt.strftime("%Y-%m")
        p["is_agent"] = p["agent"].fillna("").ne("")
        p["is_coai"] = p["coauthor_ai"].fillna("").ne("")
        p["is_ai"] = p["is_agent"] | p["is_coai"] | (p["disclosure"] == 1)
        p["m30"] = (p["merged"] == 1) & (p["ttm_days"] <= 30)
        p["m14"] = (p["merged"] == 1) & (p["ttm_days"] <= 14)
        p["m60"] = (p["merged"] == 1) & (p["ttm_days"] <= 60)
        # core status of the author in the PR's month: >= CORE_MIN accepted commits in months m-12..m-1
        mi = p["mo"].map(MI).fillna(-1).astype(int).values
        prior = np.zeros(len(p), np.int64)
        for k, (a, m) in enumerate(zip(p["author_key"].values, mi)):
            if m >= 0 and a in aidx: prior[k] = cum[aidx[a], m] - cum[aidx[a], max(m - 12, 0)]
        p["core"] = prior >= CORE_MIN
        # newcomer return: another (non-automation) pull request by the same identity within 183 days
        p = p.sort_values(["author_key", "created", "num"])
        nxt = p.groupby("author_key")["created"].shift(-1)
        p["ret6"] = (nxt.notna() & ((nxt - p["created"]).dt.total_seconds() <= 183 * 86400)).astype(float)
        hum = ~p["is_agent"]; hc = hum & p["core"]; hp = hum & ~p["core"]
        g = p.groupby("mo")
        pm = pm.join(pd.DataFrame({
            "pr_all": g.size(),
            "pr_human": p[hum].groupby("mo").size(),
            "pr_agent": p[p.is_agent].groupby("mo").size(),
            "pr_ai": p[p.is_ai].groupby("mo").size(),
            "pr_coai": p[p.is_coai].groupby("mo").size(),
            "pr_disc": p[p.disclosure == 1].groupby("mo").size(),
            "pr_review_sugg": p[p.coauthor_review == 1].groupby("mo").size(),
            "pr_signed": p[p.is_agent | p.is_coai].groupby("mo").size(),
            "pr_signed_disc": p[(p.is_agent | p.is_coai) & (p.disclosure == 1)].groupby("mo").size(),
            "merged30": g["m30"].mean(),
            "merged30_human": p[hum].groupby("mo")["m30"].mean(),
            "merged14_human": p[hum].groupby("mo")["m14"].mean(),
            "merged60_human": p[hum].groupby("mo")["m60"].mean(),
            "ttm_med_human": p[hum & (p.merged == 1)].groupby("mo")["ttm_days"].median(),
            "first_sub": p[hum & (p.first_pr == 1)].groupby("mo").size(),
            "first_sub_new": p[hum & (p.first_pr == 1) & (p.prior_accepted_commit == 0)].groupby("mo").size(),
            "first_sub_merged30": p[hum & (p.first_pr == 1)].groupby("mo")["m30"].mean(),
            "first_sub_return6": p[hum & (p.first_pr == 1)].groupby("mo")["ret6"].mean(),
            "pr_human_core": p[hc].groupby("mo").size(),
            "pr_human_periph": p[hp].groupby("mo").size(),
            "merged30_human_core": p[hc].groupby("mo")["m30"].mean(),
            "merged30_human_periph": p[hp].groupby("mo")["m30"].mean(),
            "ttm_med_human_core": p[hc & (p.merged == 1)].groupby("mo")["ttm_days"].median(),
            "ttm_med_human_periph": p[hp & (p.merged == 1)].groupby("mo")["ttm_days"].median(),
        }), how="left")
    for col in ["pr_all", "pr_human", "pr_agent", "pr_ai", "pr_coai", "pr_disc", "pr_review_sugg", "pr_signed",
                "pr_signed_disc", "first_sub", "first_sub_new", "pr_human_core", "pr_human_periph"]:
        if col not in pm: pm[col] = 0
        pm[col] = pm[col].fillna(0).astype(int)
    for col in ["merged30", "merged30_human", "merged14_human", "merged60_human", "ttm_med_human", "first_sub_merged30",
                "first_sub_return6", "merged30_human_core", "merged30_human_periph", "ttm_med_human_core",
                "ttm_med_human_periph"]:
        if col not in pm: pm[col] = np.nan
    pm.loc[censored(pm.index, 30), ["merged30", "merged30_human", "first_sub_merged30", "merged30_human_core",
                                    "merged30_human_periph"]] = np.nan
    pm.loc[censored(pm.index, 14), ["merged14_human"]] = np.nan
    pm.loc[censored(pm.index, 60), ["merged60_human"]] = np.nan
    pm.loc[censored(pm.index, 183), ["first_sub_return6"]] = np.nan
    # ---- accepted side
    cm = pd.DataFrame(index=MONTHS)
    if len(c):
        c["is_agent"] = c["agent"].fillna("").ne("")
        c["is_ai"] = c["is_agent"] | c["coauthor_ai"].fillna("").ne("") | (c["disclosure"] == 1)
        g = c.groupby("mo")
        cm = cm.join(pd.DataFrame({
            "commits": g.size(), "authors": g["author_key"].nunique(),
            "newcomers": c[c.first_commit == 1].groupby("mo")["author_key"].nunique(),
            "ai_commits": c[c.is_ai].groupby("mo").size(), "disc_commits": c[c.disclosure == 1].groupby("mo").size(),
            "agent_commits": c[c.is_agent].groupby("mo").size(), "reverts": c[c.is_revert == 1].groupby("mo").size(),
            "reverted90": c[c.reverted_within_90d == 1].groupby("mo").size(),
        }), how="left")
    for col in ["commits", "authors", "newcomers", "ai_commits", "disc_commits", "agent_commits", "reverts", "reverted90"]:
        if col not in cm: cm[col] = 0
        cm[col] = cm[col].fillna(0).astype(int)
    cm["core_authors"] = core_authors
    # intake and merge detectability (2024-2025)
    intake = np.nan; mdet = np.nan
    if len(c):
        cc = c[(c["mo"] >= "2024-01") & (c["mo"] <= "2025-12")]
        if len(cc): intake = float(cc["pr"].notna().mean())
    if len(p):
        pp = p[(p["mo"] >= "2024-01") & (p["mo"] <= "2025-12") & ~p["is_agent"]]
        if len(pp): mdet = float((pp["merged"] == 1).mean())
    stats.append({"repo": repo, "intake_pr_share": intake, "merge_detect_share": mdet, "automation_top_share": auto_top})
    panel = cm.join(pm, how="left")
    panel.index.name = "month"; panel = panel.reset_index(); panel.insert(0, "repo", repo)
    rows.append(panel)
pd.DataFrame(stats).to_csv(f"{OUT}/repo_intake_stats.csv", index=False)
P = pd.concat(rows, ignore_index=True)
P.to_csv(f"{OUT}/panel_repo_month.csv.gz", index=False)
print(P.shape, P.repo.nunique())

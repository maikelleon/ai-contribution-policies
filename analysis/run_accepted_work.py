#!/usr/bin/env python3
"""Accepted work and the contributor base after the adoption of an AI-contribution rule.

Reads only the accepted-work columns of the repository-month panel (commits, authors, newcomers, reverted90,
core_authors) and the per-author monthly commit counts. No pull-request column and no AI-signature or disclosure
column is opened: PANEL_COLS is enforced when the panel is loaded.

Modes
  --dry-run            placebo run: no repository with a rule of its own is read. Half of the repositories without a
                       rule, drawn at random, receive the treatment rows (adoption month, family, onset, commit day)
                       of randomly drawn adopters; the other half is the comparison group. Output goes to out/dryrun
                       and is labeled a placebo run, not results.
  --flow-only          sample counts on the dates of the registry; nothing is estimated.
  --confirm HASH       estimates on the real dates. Refused unless HASH equals the SHA-256 of the analysis code
                       (code_hash()), release.json exists beside this script (written when the amendment to the
                       analysis plan of the companion study is in force), and the treatment table comes from
                       adjudicated codes (clean_core column filled).
Outputs (out/confirmatory or out/dryrun)
  estimates.csv   every cell x outcome x window x estimator: estimate, intervals, MDE, equivalence test, pre-trend
                  test, relative-magnitude bounds, randomization p-value, evidence class
  curves.csv      event-time estimates with pointwise 95 percent intervals and the adopters and cohorts behind them
  contrasts.csv   differences between families (joint bootstrap)
  secondary.csv   incumbent exit, adoption hazard
  robustness.csv  prespecified checks
  ledger.csv      one row per conclusion with its evidence class
  sample.json, balance.csv, cohorts.csv, run_info.json
Usage
  python3 -I run_accepted_work.py --dry-run [--B 50 --R 50]
  python3 -I run_accepted_work.py --confirm <hash> --extracted 2026-12-01
"""
import argparse, hashlib, json, os, re, sys, time, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore", message="Mean of empty slice")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import didlib as dk          # noqa: E402
import authorlib as au       # noqa: E402
REB = os.environ.get("ACCEPTED_WORK_DATA", "/home/claude/work/paperA/data_freeze")   # folder with the extracted series (freeze build)

PANEL_COLS = ["repo", "month", "commits", "authors", "newcomers", "reverted90", "core_authors"]
CFG = dict(START="2019-01", END="2026-10", windows=[(0, 6), (7, 12)], base="g-1", activity_min=2.0,
           adoption_from="2023-01", early_cut="2026-01", control_activity_year=("2025-01", "2025-12"),
           SESOI={"count": 0.12, "share": float("nan"), "log_odds": 0.12}, rr_mbar=[0.5, 1.0, 2.0], pre=(-6, -2),
           match_k=3, min_window_adopters=3, hazard_from="2023-01", survival_from="2022-01", automation_max=0.5, revert_followup_days=90,
           seed_boot=20261216, seed_ri=20261217, seed_placebo=77)
# outcome id -> (panel column, transform, type)
OUT = {"commits": ("commits", "log1p", "count"), "contributors": ("authors", "log1p", "count"),
       "newcomers": ("newcomers", "log1p", "count"), "reverted": ("revert_rate", "raw", "share")}
MAIN = ["commits", "contributors", "newcomers"]
KIND = {k: v[2] for k, v in OUT.items()}      # series added later (people-only counts, contributors by position) are counts
CORE_MIN = 10                                  # accepted commits in the 12 months up to and including the month
COV = [("mean", "commits"), ("growth", "commits"), ("mean", "contributors"), ("mean", "newcomers"), ("last", "CAP"),
       ("mean", "PEER"), ("static", "org_governed"), ("static", "ai_product")]
FAMILIES = {"ban": "ban", "conditional, mandatory disclosure": "conditional_mandatory", "conditional, other": "conditional_other"}
GOV = {"astral-sh/.github", "cilium/community", "cloudnative-pg/governance", "kubernetes/community",
       "open-telemetry/community", "openedx/.github", "torchgeo/governance", "python/devguide", "servo/book",
       "bevyengine/bevy-website", "home-assistant/developers.home-assistant", "astropy/astropy-project"}
ORG_GOV = {"apache", "kubernetes", "python", "home-assistant", "open-telemetry", "openedx", "cilium", "astral-sh"}
MAILING = {"torvalds/linux", "qemu/qemu", "NetBSD/src", "gentoo/gentoo"}      # patches by mailing list or own tracker
MIRRORS = {"GNOME/libadwaita", "GNOME/loupe"}
PENDING_CONTROLS = set()   # simdjson, php-src, and gumroad were coded at the December 2026 freeze (items R11 to R13)
# Accounts of AI coding agents that commit under an identity of their own (identity strings only; no commit is
# classified by its content, trailers, or labels). Their commits count as accepted work; the accounts are counted as
# authors in the main series and removed from the counts of people in a sensitivity check.
AGENT_KEY = re.compile(r"^(gh:copilot(-swe-agent\[bot\])?|gh:claude(\[bot\])?|name:claude( .*)?|name:anthropic|"
                       r"claude-code@.*|cursoragent@cursor\.com|gh:cursor(agent)?(\[bot\])?|gh:google-labs-jules\[bot\]|"
                       r"gh:devin-ai-integration\[bot\]|codex@openai\.com|gh:chatgpt-codex-connector\[bot\]|"
                       r"openhands@all-hands\.dev|gh:openhands-agent|gh:sweep-ai\[bot\]|bot@taliesin\.ai|gh:taliesin-ai|"
                       r".*@multica\.ai|multica@wails\.io|agent@.*|.*[.-]agent@.*|gh:.*-agent)$")
CODE_FILES = [os.path.join(HERE, f) for f in ("run_accepted_work.py", "build_treatment.py", "didlib.py", "authorlib.py")]


def code_hash():
    h = hashlib.sha256()
    for f in CODE_FILES:
        h.update(os.path.basename(f).encode()); h.update(hashlib.sha256(open(f, "rb").read()).digest())
    return h.hexdigest()


def load_panel(extracted):
    path = f"{REB}/out/panel_repo_month.csv.gz"
    D = pd.read_csv(path, usecols=PANEL_COLS)
    assert sorted(D.columns) == sorted(PANEL_COLS), "only accepted-work columns may be read"
    with np.errstate(all="ignore"):
        D["revert_rate"] = D.reverted90 / D.commits.replace(0, np.nan)
    # months whose 90-day follow-up runs past the extraction date have no revert measure yet
    ext = pd.Timestamp(extracted)
    cens = [m for m in sorted(set(D.month))
            if pd.Period(m, "M").end_time.normalize() + pd.Timedelta(days=CFG["revert_followup_days"]) > ext]
    D.loc[D.month.isin(cens), "revert_rate"] = np.nan
    return D


def build_panel(D, units, G, end, static, extra, extra_months, transform="log1p"):
    months = [dk.i2m(i) for i in range(dk.m2i(CFG["START"]), dk.m2i(end) + 1)]
    D = D[(D.month >= CFG["START"]) & (D.month <= end) & D.repo.isin(units)]
    Y = {}
    spec = {k: (v[0], v[1]) for k, v in OUT.items()}; spec["CAP"] = ("core_authors", "log1p")
    for oid, (col, tr) in spec.items():
        a = D.pivot_table(index="repo", columns="month", values=col, aggfunc="first").reindex(index=units, columns=months).values.astype(float)
        Y[oid] = (np.arcsinh(a) if transform == "asinh" else np.log1p(a)) if tr == "log1p" else a
    j0 = extra_months.index(months[0])
    for k, arr in extra.items(): Y[k] = arr[:, j0:j0 + len(months)].copy()
    return dk.Panel(units=units, months=months, Y=Y, G=np.asarray(G), static=static)


def boot_cells(P, cells, C, spec, windows, nyt_pool, B, seed, pre, clusters=None):
    """Joint pairs cluster bootstrap for several cells (name -> adopter indices): one resample of adopters and of
    never-treated units per replicate, the reported estimator re-estimated on each. With clusters (unit -> label),
    whole clusters are resampled. Returns {(cell, window): draws, (cell, 'curve'): B x n_e, (cell, 'pre'): draws}."""
    rng = np.random.default_rng(seed)
    C = np.asarray(C, int); N = np.asarray(nyt_pool, int)
    members = {k: set(np.asarray(v).tolist()) for k, v in cells.items()}
    E = list(range(spec.emin, spec.emax + 1)); iend = P.iend(spec.oc)
    out = {(k, w): [] for k in cells for w in list(windows) + ["pre", "curve"]}
    if clusters is not None:
        labs = sorted(set(clusters[i] for i in np.concatenate([N, C])))
        byc = {l: ([i for i in N if clusters[i] == l], [i for i in C if clusters[i] == l]) for l in labs}
    for _ in range(B):
        if clusters is None:
            n_b = rng.choice(N, len(N), replace=True); c_b = rng.choice(C, len(C), replace=True)
        else:
            pick = rng.choice(len(labs), len(labs), replace=True)
            n_b = np.array([i for p in pick for i in byc[labs[p]][0]], int); c_b = np.array([i for p in pick for i in byc[labs[p]][1]], int)
        for k, mem in members.items():
            a_b = np.array([i for i in n_b if i in mem], int)
            if len(a_b) == 0 or len(c_b) < 2:
                for w in windows: out[(k, w)].append(np.nan)
                out[(k, "pre")].append(np.nan); out[(k, "curve")].append([np.nan] * len(E)); continue
            d = dk.DiD(P, a_b, c_b, spec, nyt_pool=n_b)
            cur = d.event_curve()
            out[(k, "curve")].append([cur.get(e, np.nan) for e in E])
            out[(k, "pre")].append(dk.window_mean(cur, *pre))
            for (a, b) in windows:
                bal = dk.balanced_cohorts(d.cohorts, a, b, P.i0, iend)
                out[(k, (a, b))].append(dk.window_mean(d.event_curve(bal), a, b) if bal else np.nan)
    return {k: np.array(v, float) for k, v in out.items()}


def main():
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--confirm", metavar="CODE_HASH"); mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--flow-only", action="store_true", help="sample counts on the real dates; nothing is estimated")
    ap.add_argument("--treatment", default=os.path.join(HERE, "..", "build", "treatment_A.csv"))
    ap.add_argument("--extracted", default="2026-11-10", help="day the commit histories were extracted")
    ap.add_argument("--B", type=int, default=999); ap.add_argument("--R", type=int, default=1000)
    ap.add_argument("--seed-placebo", type=int, default=CFG["seed_placebo"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--light", action="store_true", help="dry runs only: main cells with the doubly robust estimator, nothing else")
    args = ap.parse_args()
    if not args.confirm and not args.dry_run and not args.flow_only:
        sys.exit("Refused: use --dry-run for a placebo code test, --flow-only for sample counts, or --confirm <code hash>.")
    chash = code_hash()
    T_all = pd.read_csv(args.treatment, dtype=str).fillna("")
    if args.confirm:
        if args.confirm != chash:
            sys.exit(f"Refused: the code on disk (hash {chash}) differs from the fixed analysis code ({args.confirm}).")
        rel = os.path.join(HERE, "release.json")
        if not os.path.exists(rel):
            sys.exit("Refused: release.json is missing. Estimates on real dates wait for the plan amendment that "
                     "assigns accepted-work outcomes through October 2026 to this study.")
        if not (T_all.clean_core != "").any():
            sys.exit("Refused: the treatment table was not built from adjudicated codes (clean_core is empty).")
    outdir = args.out or os.path.join(HERE, "..", "out", "confirmatory" if args.confirm else ("flow" if args.flow_only else "dryrun"))
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time(); B, R = args.B, args.R; W = CFG["windows"]
    D = load_panel(args.extracted)
    END = min(CFG["END"], D.month.max())
    repos = sorted(set(D.repo)); lower = {r.lower(): r for r in repos}
    grp = {l.split("\t")[0]: l.split("\t")[1].strip() for l in open(f"{REB}/api_order.txt")}
    stats = pd.read_csv(f"{REB}/out/repo_intake_stats.csv", usecols=["repo", "automation_top_share"]).set_index("repo")
    orig = pd.read_csv(f"{REB}/coding/original_units.csv", dtype=str).fillna("")
    orig["repo"] = orig.repo.str.lower().map(lower); orig = orig[orig.repo.notna()]
    flow = {"registry_repositories_with_a_rule": int(len(T_all)),
            "rule_outside_the_repository_or_intake_closed": int((~T_all.family.isin(FAMILIES)).sum()),
            "not_in_panel": sorted(set(T_all.repo) - set(repos))}
    T = T_all[T_all.repo.isin(repos) & T_all.family.isin(FAMILIES)].copy()
    adopt_real = {r: m for r, m in zip(T_all.repo, T_all.adoption_month)}       # for peer exposure (dates of all rules)
    never_real = [r for r in repos if r not in set(T_all.repo) and r not in GOV and r not in PENDING_CONTROLS
                  and grp.get(r, "") in ("control_clean", "")]
    if args.dry_run:
        # placebo: only repositories without a rule are read. Half of them, drawn at random, receive the treatment
        # rows of randomly drawn adopters (adoption month, family, onset, commit day); the rest are the comparison.
        rng0 = np.random.default_rng(args.seed_placebo)
        pool0 = sorted(never_real); pick = rng0.permutation(len(pool0))[: len(pool0) // 2]
        Tp = T.iloc[rng0.choice(len(T), len(pick), replace=False)].copy()
        mp = dict(zip(Tp.repo, [pool0[i] for i in pick])); Tp["repo"] = Tp.repo.map(mp)
        tr = orig.role == "treated"
        o_t = orig[tr & orig.repo.isin(mp)].copy(); o_t["repo"] = o_t.repo.map(mp)
        orig = pd.concat([o_t, orig[(orig.role == "control") & orig.repo.isin(set(pool0) - set(Tp.repo))]], ignore_index=True)
        adopt_real = {mp[r]: m for r, m in adopt_real.items() if r in mp}
        T = Tp; repos = sorted(pool0); D = D[D.repo.isin(repos)]
    T = T.set_index("repo")
    adopt = {r: T.loc[r] for r in T.index if T.loc[r, "adoption_month"] >= CFG["adoption_from"]}
    never = [r for r in never_real if r not in T.index]
    units = sorted(adopt) + never; n = len(units); idx = np.arange(n)
    G = np.array([dk.m2i(adopt[r]["adoption_month"]) if r in adopt else dk.NEVER for r in units])
    iEND = dk.m2i(END)
    def attr(i, k): return adopt[units[i]][k] if units[i] in adopt else ""
    static = {"org_governed": np.array([float(r.split("/")[0] in ORG_GOV) for r in units]),
              "ai_product": np.array([float(grp.get(r, "") == "excluded_ai_adjacent") for r in units]),
              "automation_dom": np.array([float((stats.loc[r, "automation_top_share"] if r in stats.index else 0) > CFG["automation_max"]) for r in units])}
    au.configure(REB, CFG["START"], END)
    AM = au.load_author_months(repos)
    m_all = [dk.i2m(i) for i in range(dk.m2i(CFG["START"]), iEND + 1)]
    adopt_any = {r: dk.m2i(m) for r, m in adopt_real.items() if m}
    extra = {"PEER": au.peer_exposure(AM, units, adopt_any, m_all)}
    # ---- accounts of AI coding agents among the authors: counted in the main series, removed in a sensitivity check
    AG_act, AG_new, AMp = {}, {}, {}
    ag_stat = {"author_months": 0, "agent_author_months": 0, "repositories": len(AM), "repositories_with_agent_accounts": 0, "first_month": ""}
    for r, (keys, M) in AM.items():
        ag = np.array([bool(AGENT_KEY.match(k)) for k in keys], bool)
        ag_stat["author_months"] += int((M > 0).sum())
        if ag.any():
            Ma = M[ag] > 0
            ag_stat["agent_author_months"] += int(Ma.sum()); ag_stat["repositories_with_agent_accounts"] += 1
            fst = np.zeros(M.shape[1])
            for row in Ma: fst[int(np.argmax(row))] += 1
            AG_act[r] = Ma.sum(axis=0).astype(float); AG_new[r] = fst
            fm = m_all[int(np.argmax(Ma.any(axis=0)))]
            ag_stat["first_month"] = min(ag_stat["first_month"] or fm, fm)
        AMp[r] = ([k for k, a in zip(keys, ag) if not a], M[~ag])
    def raw(col):
        return D[D.repo.isin(units)].pivot_table(index="repo", columns="month", values=col, aggfunc="first").reindex(index=units, columns=m_all).values.astype(float)
    zero = np.zeros(len(m_all))
    A_act = np.array([AG_act.get(r, zero) for r in units]); A_new = np.array([AG_new.get(r, zero) for r in units])
    raw_auth = raw("authors")
    am_cnt = np.array([(AM[r][1] > 0).sum(axis=0) if r in AM else np.full(len(m_all), np.nan) for r in units], float)
    both = ~np.isnan(raw_auth) & ~np.isnan(am_cnt)
    ag_stat["author_series_equal_to_author_month_files"] = float(np.mean(raw_auth[both] == am_cnt[both])) if both.any() else float("nan")
    extra["contributors_people"] = np.log1p(np.clip(raw_auth - A_act, 0, None))
    extra["newcomers_people"] = np.log1p(np.clip(raw("newcomers") - A_new, 0, None))
    # ---- active contributors by position: core (at least CORE_MIN accepted commits in the 12 months up to and
    #      including the month) and peripheral (the other authors active in the month)
    core_a = np.full((len(units), len(m_all)), np.nan); peri_a = np.full((len(units), len(m_all)), np.nan)
    for u, r in enumerate(units):
        if r not in AM: continue
        M = AM[r][1]; c = np.concatenate([np.zeros((M.shape[0], 1), np.int64), np.cumsum(M, axis=1)], axis=1)
        for t in range(M.shape[1]):
            on = M[:, t] > 0; trail = c[:, t + 1] - c[:, max(t - 11, 0)]
            core_a[u, t] = int((on & (trail >= CORE_MIN)).sum()); peri_a[u, t] = int((on & (trail < CORE_MIN)).sum())
    miss = np.isnan(raw_auth); core_a[miss] = np.nan; peri_a[miss] = np.nan
    extra["contributors_core"] = np.log1p(core_a); extra["contributors_peripheral"] = np.log1p(peri_a)
    def panel(Gx, transform="log1p"): return build_panel(D, units, Gx, END, static, extra, m_all, transform)
    P = panel(G)
    # ---- sample rule: at least two active contributors a month on average in the 12 months before adoption
    #      (never-treated repositories: calendar 2025)
    def act_ok(i):
        if G[i] < dk.NEVER: cols = [P.col(t) for t in range(int(G[i]) - 12, int(G[i]))]
        else: cols = [P.col(t) for t in range(dk.m2i(CFG["control_activity_year"][0]), dk.m2i(CFG["control_activity_year"][1]) + 1)]
        cols = [c for c in cols if c is not None]
        v = np.expm1(P.Y["contributors"][i, cols]) if cols else np.array([np.nan])
        with np.errstate(all="ignore"): return bool(np.nanmean(v) >= CFG["activity_min"])
    act = np.array([act_ok(i) for i in idx])
    isA = G < dk.NEVER; inwin = G <= iEND
    def sample(keep=None):
        base = act if keep is None else (act & keep)
        return idx[isA & inwin & base], idx[~isA & base], idx[isA & base]      # adopters, never-treated, adopters incl. later
    A_s, C_s, N_s = sample()
    fam_of = lambda i: FAMILIES.get(attr(i, "family"), "")
    cells_fam = {"pooled": A_s, "ban": np.array([i for i in A_s if fam_of(i) == "ban"], int),
                 "conditional_mandatory": np.array([i for i in A_s if fam_of(i) == "conditional_mandatory"], int),
                 "conditional_other": np.array([i for i in A_s if fam_of(i) == "conditional_other"], int)}
    cells_fam["conditional"] = np.concatenate([cells_fam["conditional_mandatory"], cells_fam["conditional_other"]])
    def nbal(A, a, b):
        return int(sum(1 for i in A if int(G[i]) + b <= iEND and int(G[i]) - 12 >= P.i0))
    flow.update({"panel_end": END, "adopters_in_panel": int(isA.sum()), "adopters_adopting_after_panel_end": int((isA & ~inwin).sum()),
                 "adopters_active": int(len(A_s)), "never_treated_in_panel": int((~isA).sum()), "never_treated_active": int(len(C_s)),
                 "by_family_active": {k: int(len(v)) for k, v in cells_fam.items()},
                 "balanced": {f"[{a},{b}]": {k: nbal(v, a, b) for k, v in cells_fam.items()} for a, b in W},
                 "mailing_list_or_mirror_adopters": int(sum(units[i] in MAILING | MIRRORS for i in A_s)),
                 "inherited_adopters": int(sum(attr(i, "inherited") == "1" for i in A_s)),
                 "content_changed_later_adopters": int(sum(attr(i, "content_changed_later") == "1" for i in A_s)),
                 "agent_accounts": ag_stat})
    flow["adoption_year_active"] = {y: int(sum(dk.i2m(int(G[i]))[:4] == y for i in A_s)) for y in ("2023", "2024", "2025", "2026")}
    flow["cohorts_active"] = int(len(set(int(G[i]) for i in A_s)))
    flow["label"] = "sample counts" if not args.dry_run else "PLACEBO RUN: repositories without a rule, treatment rows assigned at random"
    json.dump(flow, open(f"{outdir}/sample.json", "w"), indent=1)
    print("sample:", {k: flow[k] for k in ("adopters_active", "never_treated_active", "balanced")}, flush=True)
    coh = pd.DataFrame({"month": [dk.i2m(int(G[i])) for i in A_s], "family": [fam_of(i) for i in A_s]})
    coh = coh.groupby(["month", "family"]).size().unstack(fill_value=0)
    coh["months_after"] = [iEND - dk.m2i(m) for m in coh.index]
    coh.to_csv(f"{outdir}/cohorts.csv")
    if args.flow_only:
        print("flow only:", outdir); return

    rows, curves, contrasts, secondary, rob = [], [], [], [], []
    E = list(range(-12, 13))

    def estimate(Px, oid, cells, C, nyt, tag, methods=("dr", "unc"), cov=None, ri=True, Bx=None):
        cells = {k: np.asarray(v, int) for k, v in cells.items() if len(v) >= 3}
        res = {}
        if not cells or len(C) < 2: return res
        Gx = Px.G
        for method in methods:
            spec = dk.Spec(oc=oid, method=method, base=CFG["base"], cov_spec=(COV if cov is None else cov) if method == "dr" else [])
            bs = boot_cells(Px, cells, C, spec, W, nyt, Bx or B, CFG["seed_boot"], CFG["pre"])
            for k, A in cells.items():
                d = dk.DiD(Px, A, C, spec, nyt_pool=nyt); cur = d.event_curve(); cnt = d.event_counts()
                fixed = [g for g in d.cohorts if g - 6 >= Px.i0 and g + 6 <= Px.iend(oid)]
                curf = d.event_curve(fixed) if fixed else {}
                cb = bs[(k, "curve")]
                for j, e in enumerate(E):
                    col = cb[:, j]; col = col[~np.isnan(col)]
                    lo, hi = (np.percentile(col, [2.5, 97.5]) if len(col) > 10 else (np.nan, np.nan))
                    curves.append({"tag": tag, "cell": k, "outcome": oid, "method": method, "e": e, "att": cur.get(e, np.nan),
                                   "lo95": lo, "hi95": hi, "n_adopters": cnt[e][0], "n_cohorts": cnt[e][1],
                                   "att_fixed_composition": curf.get(e, np.nan) if -6 <= e <= 6 else np.nan})
                jpre = [E.index(e) for e in range(CFG["pre"][0], CFG["pre"][1] + 1)]
                Wd, df, pW = dk.pretrend_wald([cur.get(e, np.nan) for e in range(CFG["pre"][0], CFG["pre"][1] + 1)], cb[:, jpre])
                for (a, b) in W:
                    bal = dk.balanced_cohorts(d.cohorts, a, b, Px.i0, Px.iend(oid))
                    nb = int(sum(np.sum(Gx[A] == g) for g in bal)) if bal else 0
                    est = dk.window_mean(d.event_curve(bal), a, b) if nb >= CFG["min_window_adopters"] else np.nan
                    rip = None
                    if ri and method == "dr" and R > 0 and not np.isnan(est):
                        _, rip, _ = dk.randomization(Px, A, C, spec, a, b, R=R, seed=CFG["seed_ri"], nyt_pool=nyt)
                    s = dk.summarize(est, bs[(k, (a, b))], CFG["SESOI"][KIND.get(oid, "count")], rip)
                    if np.isnan(est): s["class"] = "not estimated"
                    rr = {}
                    for mb in CFG["rr_mbar"]:
                        lo, hi, _ = dk.rr_relative_magnitude(est, (s["ci95_lo"], s["ci95_hi"]), cur, a, b, mb)
                        rr[f"rr_M{mb:g}_lo"] = lo; rr[f"rr_M{mb:g}_hi"] = hi
                    rows.append({"tag": tag, "cell": k, "outcome": oid, "method": method, "window": f"[{a},{b}]",
                                 "n_adopters": len(A), "n_balanced": nb,
                                 "n_balanced_cohorts": len(bal), "n_controls": len(C),
                                 "pre_mean": dk.window_mean(cur, *CFG["pre"]), "pretrend_wald": Wd, "pretrend_df": df,
                                 "pretrend_p": pW, **rr, **s})
                    res[(method, k, (a, b))] = (est, bs[(k, (a, b))])
        return res

    # ---------------------------------------------------------------- main cells: pooled and families
    RES = {}
    if args.light and not args.dry_run: sys.exit("Refused: --light is for placebo runs only.")
    def ri_p(actual, null):
        null = np.asarray([v for v in null if not np.isnan(v)], float)
        return float((np.sum(np.abs(null) >= abs(actual)) + 1) / (len(null) + 1)) if len(null) else None
    def label_ri(k1, k2, fn):
        """Randomization inference for a difference between two families: family labels are permuted among the
        adopters of the two families (adoption months stay), and fn(members) re-estimates one family's cell."""
        if R <= 0: return []
        A1, A2 = np.asarray(cells_fam[k1], int), np.asarray(cells_fam[k2], int)
        U = np.concatenate([A1, A2]); rng = np.random.default_rng(CFG["seed_ri"]); null = []
        for _ in range(R):
            pm = rng.permutation(U); null.append(fn(pm[:len(A1)]) - fn(pm[len(A1):]))
        return null
    for oid in OUT:
        RES[oid] = estimate(P, oid, cells_fam, C_s, N_s, "main", methods=("dr",) if args.light else ("dr", "unc"))
        print("  main", oid, round(time.time() - t0), "s", flush=True)
        for k1, k2 in (("ban", "conditional"), ("ban", "conditional_mandatory"), ("conditional_mandatory", "conditional_other")):
            for w in W:
                e1, b1 = RES[oid].get(("dr", k1, w), (np.nan, None)); e2, b2 = RES[oid].get(("dr", k2, w), (np.nan, None))
                if b1 is None or b2 is None or np.isnan(e1) or np.isnan(e2): continue
                rip = None
                if oid in MAIN and w == W[0]:
                    spec = dk.Spec(oc=oid, method="dr", base=CFG["base"], cov_spec=COV)
                    def cell_est(mem, spec=spec, w=w):
                        if len(mem) < CFG["min_window_adopters"]: return np.nan
                        est, d, bal = dk.estimate_window(P, mem, C_s, spec, w[0], w[1], nyt_pool=N_s)
                        nb = int(sum(np.sum(G[mem] == g) for g in bal)) if bal else 0
                        return est if nb >= CFG["min_window_adopters"] else np.nan
                    rip = ri_p(e1 - e2, label_ri(k1, k2, cell_est))
                s = dk.summarize(e1 - e2, b1 - b2, CFG["SESOI"][OUT[oid][2]], rip)
                contrasts.append({"outcome": oid, "window": f"[{w[0]},{w[1]}]", "contrast": f"{k1} - {k2}", **s})
        print("  contrasts", oid, round(time.time() - t0), "s", flush=True)
    # ---------------------------------------------------------------- adoption period (whom the estimates speak to)
    early = np.array([i for i in A_s if dk.i2m(int(G[i])) < CFG["early_cut"]], int)
    later = np.array([i for i in A_s if dk.i2m(int(G[i])) >= CFG["early_cut"]], int)
    for oid in ([] if args.light else MAIN):
        estimate(P, oid, {"adopted_before_2026": early, "adopted_in_2026": later}, C_s, N_s, "period", methods=("dr",), ri=False)
    for oid in ([] if args.light else ["contributors_core", "contributors_peripheral"]):
        estimate(P, oid, {"pooled": A_s}, C_s, N_s, "position", methods=("dr",))
    print("  period and position done", round(time.time() - t0), "s", flush=True)

    # ---------------------------------------------------------------- incumbent exit
    try:
        starts = list(range(dk.m2i(CFG["survival_from"]), iEND + 1))
        Cells = au.incumbent_cells(AM, units, starts); sidx = {s: k for k, s in enumerate(starts)}
        pool = np.concatenate([N_s, C_s]); EX = {}
        CellsP = au.incumbent_cells(AMp, units, starts)
        for name, trt, Cx in (("pooled", cells_fam["pooled"], Cells), ("ban", cells_fam["ban"], Cells),
                              ("conditional", cells_fam["conditional"], Cells),
                              ("pooled, accounts of AI coding agents removed", cells_fam["pooled"], CellsP)):
            Rw = au.survival_rows(Cx, sidx, G, list(trt), list(pool), iEND)
            n_ad = int(len(set(Rw[Rw[:, 2] == 1, 0].astype(int)))) if len(Rw) else 0
            est = au.survival_fit(Rw) if n_ad >= CFG["min_window_adopters"] else np.nan
            bb = au.survival_bootstrap(Rw, N_s, C_s, B, CFG["seed_boot"])
            rip = None
            if R > 0 and not np.isnan(est):          # adoption months permuted among all adopters, as for the main cells
                rng = np.random.default_rng(CFG["seed_ri"]); gv = G[N_s].copy(); null = []
                for _ in range(R):
                    G2 = G.copy(); G2[N_s] = rng.permutation(gv)
                    null.append(au.survival_fit(au.survival_rows(Cx, sidx, G2, list(trt), list(pool), iEND)))
                rip = ri_p(est, null)
            s = dk.summarize(est, bb, CFG["SESOI"]["log_odds"], rip); EX[name] = (est, bb)
            if np.isnan(est): s["class"] = "not estimated"
            secondary.append({"analysis": "incumbent exit", "cell": name, "outcome": "exit within six months (log odds ratio)",
                              "n_adopters": n_ad,
                              "incumbents_post": int(Rw[(Rw[:, 2] == 1) & (Rw[:, 3] == 1), 5].sum()) if len(Rw) else 0,
                              "exits_post": int(Rw[(Rw[:, 2] == 1) & (Rw[:, 3] == 1), 6].sum()) if len(Rw) else 0, **s})
        (e1, b1), (e2, b2) = EX["ban"], EX["conditional"]      # the same resamples in every cell: a joint bootstrap
        if not (np.isnan(e1) or np.isnan(e2)):
            fit_exit = lambda mem: au.survival_fit(au.survival_rows(Cells, sidx, G, list(mem), list(pool), iEND))
            rip = ri_p(e1 - e2, label_ri("ban", "conditional", fit_exit)) if R > 0 else None
            s = dk.summarize(e1 - e2, b1 - b2, CFG["SESOI"]["log_odds"], rip)
            secondary.append({"analysis": "incumbent exit", "cell": "ban - conditional", "outcome": "difference in log odds ratios", **s})
    except Exception as e:
        secondary.append({"analysis": "incumbent exit", "cell": "error", "outcome": repr(e)[:200]})
    print("  incumbent exit done", round(time.time() - t0), "s", flush=True)

    # ---------------------------------------------------------------- outputs (written once, at the end)
    def finish():
        Edf = pd.DataFrame(rows); Cn = pd.DataFrame(contrasts); S = pd.DataFrame(secondary)
        Edf.to_csv(f"{outdir}/estimates.csv", index=False); Cn.to_csv(f"{outdir}/contrasts.csv", index=False)
        pd.DataFrame(curves).to_csv(f"{outdir}/curves.csv", index=False); S.to_csv(f"{outdir}/secondary.csv", index=False)
        pd.DataFrame(rob).to_csv(f"{outdir}/robustness.csv", index=False)
        keep_cols = ["tag", "cell", "outcome", "window", "est", "ci95_lo", "ci95_hi", "ci90_lo", "ci90_hi", "mde", "sesoi", "ri_p", "class"]
        led = [Edf[(Edf.method == "dr")].reindex(columns=keep_cols)] if len(Edf) else []
        if len(Cn): led.append(Cn.assign(tag="family contrast", cell=Cn.contrast).reindex(columns=keep_cols))
        if len(S) and "est" in S: led.append(S.assign(tag=S.analysis, window="").reindex(columns=keep_cols))
        pd.concat(led, ignore_index=True).to_csv(f"{outdir}/ledger.csv", index=False)
        json.dump({"confirm": args.confirm, "dry_run": args.dry_run, "light": args.light, "seed_placebo": args.seed_placebo if args.dry_run else None, "code_hash": chash, "B": B, "R": R, "config": CFG, "end": END,
                   "extracted": args.extracted, "treatment_file": os.path.abspath(args.treatment),
                   "treatment_sha256": hashlib.sha256(open(args.treatment, "rb").read()).hexdigest(),
                   "adjudicated": bool((T_all.clean_core != "").any()), "n_units": n, "seconds": round(time.time() - t0),
                   "label": "estimates" if args.confirm else "PLACEBO RUN: repositories without a rule, treatment rows assigned at random; not results"},
                  open(f"{outdir}/run_info.json", "w"), indent=1, default=str)
        print("done:", outdir, "cells", len(Edf), "contrasts", len(Cn), "secondary", len(S), "robustness", len(rob), "seconds", round(time.time() - t0))

    if args.light:
        finish(); return

    # ---------------------------------------------------------------- adoption hazard (accepted-work covariates)
    try:
        HT = ["activity", "growth", "newcomers", "peer", "capacity", "org", "peer_x_late"]
        H = []
        for i in np.concatenate([N_s, C_s]):
            for t in range(dk.m2i(CFG["hazard_from"]), iEND + 1):
                if t > G[i]: break
                j1 = P.col(t - 1); a3 = [P.col(x) for x in range(t - 3, t)]; b3 = [P.col(x) for x in range(t - 6, t - 3)]
                if j1 is None or any(x is None for x in a3 + b3): continue
                with np.errstate(all="ignore"):
                    f = [np.nanmean(P.Y["commits"][i, a3]), np.nanmean(P.Y["commits"][i, a3]) - np.nanmean(P.Y["commits"][i, b3]),
                         np.nanmean(P.Y["newcomers"][i, a3]), P.Y["PEER"][i, j1], P.Y["CAP"][i, j1]]
                H.append([i, t, float(t == G[i])] + f + [static["org_governed"][i]])
        H = np.array(H, float)
        F = H[:, 3:8].copy(); miss = np.isnan(F)
        mu = np.nanmean(F, axis=0); sd = np.nanstd(F, axis=0); sd[(sd == 0) | np.isnan(sd)] = 1.0
        Z = np.where(miss, 0.0, (F - mu) / sd)
        late = (H[:, 1] >= dk.m2i(CFG["early_cut"])).astype(float)
        q = (H[:, 1].astype(int) // 3); qs = sorted(set(q))
        cols = [np.ones(len(H)), Z[:, 0], Z[:, 1], Z[:, 2], Z[:, 3], Z[:, 4], H[:, 8], Z[:, 3] * late]
        names = ["const"] + HT
        for k in range(5):
            if miss[:, k].any(): cols.append(miss[:, k].astype(float)); names.append(f"missing_{k}")
        for v in qs[1:]: cols.append((q == v).astype(float)); names.append(f"q{v}")
        X = np.column_stack(cols); y = H[:, 2]; uu = H[:, 0].astype(int)
        bh = au.hazard_fit(X, y, uu); BH = au.hazard_bootstrap(X, y, uu, N_s, C_s, B, CFG["seed_boot"])
        terms = {t: (bh[names.index(t)], BH[:, names.index(t)]) for t in HT}
        terms["peer (from 2026)"] = (bh[names.index("peer")] + bh[names.index("peer_x_late")], BH[:, names.index("peer")] + BH[:, names.index("peer_x_late")])
        for t, (e_, b_) in terms.items():
            s = dk.summarize(float(e_), np.asarray(b_, float), float("nan")); s["class"] = ""      # descriptive model
            secondary.append({"analysis": "adoption hazard", "cell": t, "outcome": "first rule (log odds per standard deviation)",
                              "n_adopters": int(y.sum()), "incumbents_post": int(len(H)), **s})
    except Exception as e:
        secondary.append({"analysis": "adoption hazard", "cell": "error", "outcome": repr(e)[:200]})
    print("  hazard done", round(time.time() - t0), "s", flush=True)

    # ---------------------------------------------------------------- robustness
    def pooled(oid, Px=None, A=None, C=None, nyt=None, base=None, a=0, b=6, method="dr", nyt_on=True, cov=None):
        Px = P if Px is None else Px; A = A_s if A is None else A; C = C_s if C is None else C; nyt = N_s if nyt is None else nyt
        spec = dk.Spec(oc=oid, method=method, base=base or CFG["base"], cov_spec=(COV if cov is None else cov) if method == "dr" else [], nyt=nyt_on)
        est, d, bal = dk.estimate_window(Px, A, C, spec, a, b, nyt_pool=nyt)
        return est, (int(sum(np.sum(Px.G[A] == g) for g in bal)) if bal else 0)
    def add(check, oid, w, est, na, note=""):
        rob.append({"check": check, "outcome": oid, "window": w, "est": est, "n_adopters": na, "note": note})
    RAWY = {"commits": raw("commits"), "contributors": raw_auth, "newcomers": raw("newcomers")}
    def ratio_window(oid, a, b):
        """Unconditional contrast without a logarithm: each project's count is expressed relative to its own mean over
        months g-12 to g-1, and the change from month g-1 among a cohort's adopters is compared with the same change
        among its comparison projects. Cohorts are balanced over the window and weighted by their number of adopters;
        projects whose pre-adoption mean is zero are left out."""
        Yr = RAWY[oid]; pool_ = np.concatenate([N_s, C_s])
        bal = dk.balanced_cohorts(sorted(set(int(G[i]) for i in A_s)), a, b, P.i0, P.iend(oid))
        acc = 0.0; tot = 0
        for g in bal:
            pre = [P.col(t) for t in range(g - 12, g)]; jb = P.col(g - 1)
            with np.errstate(all="ignore"): base = np.nanmean(Yr[:, pre], axis=1)
            base[~(base > 0)] = np.nan
            tr = A_s[G[A_s] == g]; vals = []
            for e in range(a, b + 1):
                jt = P.col(g + e); co = pool_[(G[pool_] > g + e) & (G[pool_] != g)]
                d = (Yr[:, jt] - Yr[:, jb]) / base
                t_ok = tr[~np.isnan(d[tr])]; c_ok = co[~np.isnan(d[co])]
                if len(t_ok) == 0 or len(c_ok) < 2: continue
                vals.append(float(d[t_ok].mean() - d[c_ok].mean()))
            if vals: acc += len(tr) * float(np.mean(vals)); tot += len(tr)
        return (acc / tot if tot else np.nan), tot
    for oid in MAIN:
        for a, b in W:
            w = f"[{a},{b}]"
            for base in ("g-1", "mean3", "preslump", "g-2", "g-4"):
                add(f"baseline {base}", oid, w, *pooled(oid, base=base, a=a, b=b))
            add("never-treated comparison only", oid, w, *pooled(oid, a=a, b=b, nyt_on=False))
            add("unconditional estimator", oid, w, *pooled(oid, a=a, b=b, method="unc"))
            add("counts relative to the pre-adoption mean (proportion, unconditional)", oid, w, *ratio_window(oid, a, b))
            keep = (static["ai_product"] == 0) & (static["automation_dom"] == 0)
            A2, C2, N2 = sample(keep); add("without AI-tool products and automation-dominated projects", oid, w, *pooled(oid, A=A2, C=C2, nyt=N2, a=a, b=b))
            keep = np.array([r not in MAILING and r not in MIRRORS for r in units])
            A2, C2, N2 = sample(keep); add("without mailing-list projects and mirrors", oid, w, *pooled(oid, A=A2, C=C2, nyt=N2, a=a, b=b))
            keep = np.array([attr(i, "inherited") != "1" for i in idx])
            A2, C2, N2 = sample(keep); add("without rules inherited from an organization", oid, w, *pooled(oid, A=A2, C=C2, nyt=N2, a=a, b=b))
            keep = np.array([attr(i, "content_changed_later") != "1" for i in idx])
            A2, C2, N2 = sample(keep); add("without adopters whose rule changed content later", oid, w, *pooled(oid, A=A2, C=C2, nyt=N2, a=a, b=b))
            if oid in ("contributors", "newcomers"):
                add("accounts of AI coding agents removed from the count", oid, w, *pooled(oid + "_people", a=a, b=b))
            est, nm = dk.matched_did(P, A_s, C_s, oid, a, b, MAIN, k=CFG["match_k"], nyt_pool=N_s)
            add(f"matched on trajectories ({CFG['match_k']} nearest)", oid, w, est, nm)
        add("month of adoption dropped", oid, "[1,6]", *pooled(oid, a=1, b=6))
        spec = dk.Spec(oc=oid, method="dr", cov_spec=COV)
        d = dk.DiD(P, A_s, C_s, spec, nyt_pool=N_s)
        fixed = [g for g in d.cohorts if g - 6 >= P.i0 and g + 6 <= P.iend(oid)]
        add("fixed composition, months -6 to 6", oid, "[0,6]", dk.window_mean(d.event_curve(fixed), 0, 6), int(sum(np.sum(G[A_s] == g) for g in fixed)))
        loo = [dk.estimate_window(P, A_s[A_s != i], C_s, spec, 0, 6, nyt_pool=N_s[N_s != i])[0] for i in A_s if int(G[i]) + 6 <= iEND]
        add("leave one project out, minimum / maximum", oid, "[0,6]", f"{np.nanmin(loo):+.4f} / {np.nanmax(loo):+.4f}" if loo else "", len(loo))
        lco = []
        for g in sorted(set(G[A_s])):
            if g + 6 > iEND: continue
            Ag = A_s[G[A_s] != g]
            if len(Ag) >= 3: lco.append(dk.estimate_window(P, Ag, C_s, spec, 0, 6, nyt_pool=N_s[G[N_s] != g])[0])
        add("leave one cohort out, minimum / maximum", oid, "[0,6]", f"{np.nanmin(lco):+.4f} / {np.nanmax(lco):+.4f}" if lco else "", len(lco))
        # inverse hyperbolic sine instead of log(1 + y)
        Pa = panel(G, "asinh")
        add("inverse hyperbolic sine transform", oid, "[0,6]", *pooled(oid, Px=Pa))
        # organization-clustered bootstrap interval for the pooled months 0 to 6 estimate
        owner = {i: units[i].split("/")[0].lower() for i in idx}
        bo = boot_cells(P, {"pooled": A_s}, C_s, spec, [(0, 6)], N_s, min(B, 499), CFG["seed_boot"], CFG["pre"], clusters=owner)[("pooled", (0, 6))]
        bo = bo[~np.isnan(bo)]
        add("organization-clustered bootstrap, 95 percent interval", oid, "[0,6]",
            f"{np.percentile(bo, 2.5):+.4f} / {np.percentile(bo, 97.5):+.4f}" if len(bo) > 10 else "", len(A_s))
    print("  robustness A done", round(time.time() - t0), "s", flush=True)
    # onset month in place of the adoption month; dates of the introducing commits in place of landing days
    Gon = G.copy(); Gcm = G.copy()
    for i in idx[isA]:
        o = attr(i, "onset_day")
        if o and o[:7] < dk.i2m(int(G[i])): Gon[i] = dk.m2i(o[:7])
        c = attr(i, "commit_day")
        if c: Gcm[i] = dk.m2i(c[:7])
    Pon, Pcm = panel(Gon), panel(Gcm)
    for oid in MAIN:
        for a, b in W:
            w = f"[{a},{b}]"
            est, na = pooled(oid, Px=Pon, a=a, b=b)
            add("onset month in place of the adoption month", oid, w, est, na, f"{int(np.sum((G - Gon)[A_s] > 0))} adopters with onset in an earlier month")
            est, na = pooled(oid, Px=Pcm, a=a, b=b)
            add("month of the introducing commit in place of the landing month", oid, w, est, na, f"{int(np.sum((G != Gcm)[A_s]))} adopters change month")
        Ag = A_s[(G - Gon)[A_s] >= 2]
        if len(Ag) >= 3:
            d2 = dk.DiD(Pon, Ag, C_s, dk.Spec(oc=oid, method="dr", cov_spec=COV), nyt_pool=N_s)
            add("from onset to formal adoption (months 0 and 1 after onset)", oid, "[0,1]", dk.window_mean(d2.event_curve(), 0, 1), len(Ag))
    # clean core (items on which the two coders agreed before adjudication)
    if (T_all.clean_core != "").any():
        keep = np.array([(attr(i, "clean_core") == "1") if units[i] in adopt else True for i in idx])
        for oid in MAIN:
            A2, C2, N2 = sample(keep)
            for a, b in W: add("clean core", oid, f"[{a},{b}]", *pooled(oid, A=A2, C=C2, nyt=N2, a=a, b=b))
    else:
        add("clean core", "", "", np.nan, 0, "needs the adjudicated codes")
    # the earlier sample and its event months on the rebuilt accepted-work series
    o_tr = orig[orig.role == "treated"]; o_ct = set(orig[orig.role == "control"].repo)
    o_units = sorted(set(o_tr.repo)) + sorted(o_ct - set(o_tr.repo))
    if len(o_tr):
        em = o_tr.set_index("repo").event_month
        Go = np.array([dk.m2i(em[r]) if r in set(o_tr.repo) else dk.NEVER for r in o_units])
        st_o = {k: np.zeros(len(o_units)) for k in static}
        Po = build_panel(D, o_units, Go, END, st_o, {"PEER": au.peer_exposure(AM, o_units, adopt_any, m_all)}, m_all)
        Ao = np.where(Go < dk.NEVER)[0]; Co = np.where(Go == dk.NEVER)[0]
        for oid in MAIN:
            for method in ("unc", "dr"):
                spec = dk.Spec(oc=oid, method=method, cov_spec=[c for c in COV if c[0] != "static"] if method == "dr" else [])
                for (a, b) in W:
                    est, d, bal = dk.estimate_window(Po, Ao, Co, spec, a, b, nyt_pool=Ao)
                    add(f"earlier sample and event months ({len(Ao)} adopters, {len(Co)} controls), {method}", oid, f"[{a},{b}]", est,
                        int(sum(np.sum(Go[Ao] == g) for g in bal)) if bal else 0)
    print("  robustness B done", round(time.time() - t0), "s", flush=True)

    # ---------------------------------------------------------------- balance and cohorts (descriptive)
    bal_rows = []
    def pre_means(i):
        g = int(G[i]) if G[i] < dk.NEVER else dk.m2i(CFG["control_activity_year"][1]) + 1
        cols = [c for c in (P.col(t) for t in range(g - 12, g)) if c is not None]
        out = {}
        for k in ("commits", "contributors", "newcomers", "CAP"):
            with np.errstate(all="ignore"): out[k] = float(np.nanmean(np.expm1(P.Y[k][i, cols]))) if cols else np.nan
        first = np.where(~np.isnan(P.Y["commits"][i]) & (P.Y["commits"][i] > 0))[0]
        out["months_observed"] = float(len(P.months) - first[0]) if len(first) else np.nan
        return out
    PM = {i: pre_means(i) for i in idx}
    groups = {"adopters": A_s, "never treated": C_s, **{k: v for k, v in cells_fam.items() if k not in ("pooled", "conditional")}}
    for name, ix in groups.items():
        for k in ("commits", "contributors", "newcomers", "CAP", "months_observed"):
            v = np.array([PM[i][k] for i in ix], float); v = v[~np.isnan(v)]
            bal_rows.append({"group": name, "measure": k, "n": len(v), "mean": float(np.mean(v)) if len(v) else np.nan,
                             "median": float(np.median(v)) if len(v) else np.nan, "sd": float(np.std(v, ddof=1)) if len(v) > 1 else np.nan,
                             "mean_log": float(np.mean(np.log1p(v))) if len(v) else np.nan, "sd_log": float(np.std(np.log1p(v), ddof=1)) if len(v) > 1 else np.nan})
    pd.DataFrame(bal_rows).to_csv(f"{outdir}/balance.csv", index=False)
    finish()


if __name__ == "__main__":
    main()

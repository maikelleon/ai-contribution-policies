"""Author-level parts of the accepted-work study: peer exposure, incumbent exit, and the adoption model.

load_author_months(repos)
    {repo: (author keys, counts[n_authors, n_months])}: accepted (non-merge, non-automation) default-branch commits
    per author and month, from the per-repository author-month files.
peer_exposure(AM, units, adopt, months)
    Share of a repository's active authors (an accepted commit in the repository in months t-11..t) who in the same
    twelve months had an accepted commit in at least one other repository of the data whose first rule on AI
    contributions was adopted by month t. Shared contributors are observed only within the data.
incumbent_cells(AM, units, starts)  and  survival_*
    Incumbents of a repository at window start s: authors with at least 3 accepted commits in it in months
    s-12..s-1. Exit in the window: no accepted commit in the repository in six consecutive months beginning in
    s..s+5 (so the window needs data through s+10). Stacked design: for each adoption cohort g with g+10 inside the
    panel, a post window starting at g and a pre window starting at g-12, in the cohort's adopters and in
    comparison repositories (never-treated units, and adopters with G > g+10). Logit of exit on treated x post,
    treated, post, stack fixed effects and the incumbent's activity bin (3-5, 6-11, 12-29, 30+ commits), weighted so
    that each repository counts once per stack and window. Inference: pairs cluster bootstrap of repositories with
    adopters and never-treated units as strata, as for the main estimator.
hazard_fit, hazard_bootstrap
    Ridge-penalized discrete-time logit of a unit's first rule by month and its pairs cluster bootstrap; the design
    matrix is built by the caller.
configure(root, start, end) sets the folder of the author-month files and the first and last month read.
"""
import os
import numpy as np, pandas as pd
import didlib as dk
ROOT = ""
AM_START, AM_END = "2019-01", "2026-10"
AM_I0 = dk.m2i(AM_START); AM_T = dk.m2i(AM_END) - AM_I0 + 1
BIN_EDGES = [6, 12, 30]          # activity bins 3-5, 6-11, 12-29, 30+
INC_MIN, EXIT_GAP, FOLLOW = 3, 6, 6


def configure(root, start, end):
    global ROOT, AM_START, AM_END, AM_I0, AM_T
    ROOT, AM_START, AM_END = root, start, end
    AM_I0 = dk.m2i(AM_START); AM_T = dk.m2i(AM_END) - AM_I0 + 1

def load_author_months(repos):
    AM = {}
    for r in repos:
        f = f"{ROOT}/out/author_month/{r.replace('/', '__')}.csv.gz"
        if not os.path.exists(f): continue
        a = pd.read_csv(f, usecols=["author_key", "month", "commits"])
        a = a[(a.commits > 0) & (a.month >= AM_START) & (a.month <= AM_END)]
        keys = sorted(set(a.author_key)); ki = {k: i for i, k in enumerate(keys)}
        M = np.zeros((len(keys), AM_T), np.int32)
        if len(a):
            M[a.author_key.map(ki).values, a.month.map(lambda m: dk.m2i(m) - AM_I0).values] = a.commits.values
        AM[r] = (keys, M)
    return AM

def _cum(M):
    return np.concatenate([np.zeros((M.shape[0], 1), np.int64), np.cumsum(M, axis=1)], axis=1)

# ------------------------------------------------------------------ peer exposure
def peer_exposure(AM, units, adopt, months):
    """units: repository names (rows of the result); adopt: repository -> adoption month index for every repository
    known to have adopted; months: 'YYYY-MM' list (columns). Returns (len(units), len(months)) array."""
    gidx = {}; W = {}
    T = np.arange(AM_T); lo = np.maximum(T - 11, 0)
    for r, (keys, M) in AM.items():
        gi = np.array([gidx.setdefault(k, len(gidx)) for k in keys], int)
        c = _cum((M > 0).astype(np.int32))
        W[r] = (gi, (c[:, T + 1] - c[:, lo]) > 0)
    out = np.full((len(units), len(months)), np.nan)
    for j, m in enumerate(months):
        tabs = dk.m2i(m); t = tabs - AM_I0
        if not 0 <= t < AM_T: continue
        cnt = np.zeros(len(gidx), np.int32)
        for r, (gi, win) in W.items():
            if r in adopt and adopt[r] <= tabs: cnt[gi[win[:, t]]] += 1
        for u, r in enumerate(units):
            if r not in W: continue
            gi, win = W[r]; act = win[:, t]
            if not act.any(): continue
            own = 1 if (r in adopt and adopt[r] <= tabs) else 0
            out[u, j] = float(((cnt[gi[act]] - own) >= 1).mean())
    return out


# ------------------------------------------------------------------ incumbent exit
def incumbent_cells(AM, units, starts):
    """C[u, k, bin] = (incumbents, exits) for window start starts[k] (absolute month index); NaN-free zeros when
    the window does not fit the data."""
    C = np.zeros((len(units), len(starts), 4, 2), np.int64)
    for u, r in enumerate(units):
        if r not in AM: continue
        keys, M = AM[r]
        if M.shape[0] == 0: continue
        c = _cum(M)
        for k, s in enumerate(starts):
            t = s - AM_I0
            if t - 12 < 0 or t + (FOLLOW - 1) + EXIT_GAP > AM_T: continue
            n_inc = c[:, t] - c[:, t - 12]; inc = n_inc >= INC_MIN
            if not inc.any(): continue
            z = np.zeros(M.shape[0], bool)
            for d in range(FOLLOW):
                tt = t + d; z |= (c[:, tt + EXIT_GAP] - c[:, tt]) == 0
            b = np.digitize(n_inc, BIN_EDGES)
            for q in range(4):
                m = inc & (b == q); C[u, k, q, 0] = m.sum(); C[u, k, q, 1] = (m & z).sum()
    return C

def survival_rows(Cells, sidx, G, treated, pool, last_month):
    """Stacked rows: (unit, stack, treated, post, bin, n, exits, base weight). treated: adopters of the estimand;
    pool: comparison candidates (never-treated and adopters, filtered per stack by G > g+10)."""
    rows = []
    cohorts = sorted(set(int(G[i]) for i in treated if int(G[i]) + (FOLLOW - 1) + EXIT_GAP - 1 <= last_month))
    for g in cohorts:
        tr = [i for i in treated if int(G[i]) == g]
        co = [j for j in pool if int(G[j]) > g + (FOLLOW - 1) + EXIT_GAP - 1]
        for u, is_t in [(i, 1) for i in tr] + [(j, 0) for j in co]:
            for post, s in ((0, g - 12), (1, g)):
                if s not in sidx: continue
                cell = Cells[u, sidx[s]]; tot = cell[:, 0].sum()
                if tot == 0: continue
                for q in range(4):
                    if cell[q, 0] > 0: rows.append((u, g, is_t, post, q, cell[q, 0], cell[q, 1], 1.0 / tot))
    return np.array(rows, float) if rows else np.zeros((0, 8))

def survival_fit(R, mult=None):
    """Weighted logit on stacked rows; returns the treated x post coefficient (log odds ratio). mult: unit -> weight."""
    if len(R) == 0: return np.nan
    w = R[:, 7].copy()
    if mult is not None:
        w = w * np.array([mult.get(int(u), 0) for u in R[:, 0]], float)
    keep = w > 0; R = R[keep]; w = w[keep]
    if len(R) == 0: return np.nan
    stacks = sorted(set(R[:, 1].astype(int)))
    st_t = {g: (R[(R[:, 1] == g) & (R[:, 2] == 1), 7]).size for g in stacks}
    ok = np.array([st_t[int(g)] > 0 for g in R[:, 1]]); R = R[ok]; w = w[ok]
    stacks = sorted(set(R[:, 1].astype(int)))
    if not stacks or R[:, 2].sum() == 0 or (R[:, 2] == 0).sum() == 0: return np.nan
    cols = [np.ones(len(R)), R[:, 2], R[:, 3], R[:, 2] * R[:, 3]]
    cols += [(R[:, 4] == q).astype(float) for q in (1, 2, 3)]
    cols += [(R[:, 1] == g).astype(float) for g in stacks[1:]]
    X = np.column_stack(cols)
    b = dk.logit_cells(X, R[:, 5], R[:, 6], w)
    return float(b[3])

def survival_bootstrap(R, adopter_pool, never, B, seed):
    """Pairs cluster bootstrap with the main estimator's strata and seed convention."""
    rng = np.random.default_rng(seed); N = np.asarray(adopter_pool); C = np.asarray(never); out = []
    for _ in range(B):
        n_b = rng.choice(N, len(N), replace=True); c_b = rng.choice(C, len(C), replace=True)
        mult = {}
        for u in np.concatenate([n_b, c_b]): mult[int(u)] = mult.get(int(u), 0) + 1
        out.append(survival_fit(R, mult))
    return np.array(out, float)

# ------------------------------------------------------------------ adoption hazard
HAZ_TERMS = ["ai_share", "human_inflow", "unmerged", "peer", "capacity", "org", "ai_share_x_late", "peer_x_late"]

def hazard_fit(X, y, units, mult=None, l2=1.0):
    w = np.ones(len(y)) if mult is None else np.array([mult.get(int(u), 0) for u in units], float)
    keep = w > 0
    if y[keep].sum() == 0: return np.full(X.shape[1], np.nan)
    b = dk.logit_cells(X[keep], np.ones(keep.sum()), y[keep], w[keep], l2=l2)
    return b

def hazard_bootstrap(X, y, units, adopters, never, B, seed):
    rng = np.random.default_rng(seed); N = np.asarray(adopters); C = np.asarray(never); out = []
    for _ in range(B):
        n_b = rng.choice(N, len(N), replace=True); c_b = rng.choice(C, len(C), replace=True)
        mult = {}
        for u in np.concatenate([n_b, c_b]): mult[int(u)] = mult.get(int(u), 0) + 1
        out.append(hazard_fit(X, y, units, mult))
    return np.array(out, float)

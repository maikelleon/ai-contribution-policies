"""Staggered difference-in-differences for the accepted-work study.

Group-time effects with not-yet-treated and never-treated comparison units (Callaway and Sant'Anna 2021), a doubly
robust estimator with a pooled ridge-logit adoption model (Sant'Anna and Zhao 2020) next to the unconditional
contrast, selectable reference periods, window means on balanced cohorts, randomization inference over adoption
months, evidence classes, a plug-in relative-magnitude bound, a joint pre-trend test, a nearest-trajectory match,
and a binomial logit for aggregated cells. Bootstrap replicates re-estimate the reported estimator in full.
"""
import numpy as np
from dataclasses import dataclass, field

def m2i(m: str) -> int: return int(m[:4]) * 12 + int(m[5:7]) - 1
def i2m(i: int) -> str: return f"{i // 12:04d}-{i % 12 + 1:02d}"
NEVER = 10 ** 9

@dataclass
class Panel:
    units: list                 # unit ids
    months: list                # 'YYYY-MM', consecutive
    Y: dict                     # outcome -> (n_units, n_months) float array, NaN = missing
    G: np.ndarray               # adoption month index (absolute m2i) or NEVER
    static: dict = field(default_factory=dict)   # name -> (n_units,) float array (time-invariant covariates)
    def __post_init__(self):
        self.i0 = m2i(self.months[0]); self.i1 = m2i(self.months[-1])
        self.n = len(self.units)
        # last month with any observed value, per series (outcomes with follow-up windows end earlier)
        self.last = {}
        for k, a in self.Y.items():
            obs = np.where(~np.isnan(a).all(axis=0))[0]
            self.last[k] = self.i0 + int(obs[-1]) if len(obs) else self.i0 - 1
    def iend(self, oc):         # last usable month of outcome oc (absolute index)
        return min(self.i1, self.last.get(oc, self.i1))
    def col(self, t_abs):       # absolute month -> column index or None
        j = t_abs - self.i0
        return j if 0 <= j < len(self.months) else None

# ------------------------------------------------------------------ baselines and covariates

def base_value(P: Panel, oc: str, g: int, mode: str = "g-1"):
    """(n_units,) baseline values for cohort month g."""
    Y = P.Y[oc]
    if mode == "g-1": cols = [g - 1]
    elif mode == "g-2": cols = [g - 2]
    elif mode == "mean3": cols = [g - 3, g - 2, g - 1]
    elif mode == "preslump": cols = list(range(g - 12, g - 6))
    elif mode.startswith("g-") and mode[2:].isdigit(): cols = [g - int(mode[2:])]
    else: raise ValueError(mode)
    idx = [P.col(c) for c in cols]
    if any(i is None for i in idx): return np.full(P.n, np.nan)
    with np.errstate(all="ignore"):
        return np.nanmean(Y[:, idx], axis=1) if len(idx) > 1 else Y[:, idx[0]].copy()

def covariates(P: Panel, g: int, spec: list):
    """X_i(g) for all units: pre-period (g-12..g-1) means of outcome series, growth terms, and static covariates.
    spec items: ('mean', oc) | ('growth', oc) | ('last', series) | ('static', name)."""
    cols = []
    for kind, name in spec:
        if kind == "mean":
            idx = [P.col(c) for c in range(g - 12, g)]
            idx = [i for i in idx if i is not None]
            with np.errstate(all="ignore"): v = np.nanmean(P.Y[name][:, idx], axis=1) if idx else np.full(P.n, np.nan)
        elif kind == "growth":
            a = [P.col(c) for c in range(g - 6, g)]; b = [P.col(c) for c in range(g - 12, g - 6)]
            a = [i for i in a if i is not None]; b = [i for i in b if i is not None]
            with np.errstate(all="ignore"):
                v = (np.nanmean(P.Y[name][:, a], axis=1) - np.nanmean(P.Y[name][:, b], axis=1)) if a and b else np.full(P.n, np.nan)
        elif kind == "last":          # value of a series in month g-1
            j = P.col(g - 1)
            v = P.Y[name][:, j].copy() if j is not None else np.full(P.n, np.nan)
        elif kind == "static":
            v = P.static[name].astype(float)
        else: raise ValueError(kind)
        cols.append(v)
    return np.column_stack(cols) if cols else np.zeros((P.n, 0))

def _logit_fit(X, y, l2=1.0, iters=50):
    """Newton-Raphson logistic regression with an L2 penalty (no penalty on the intercept)."""
    Z = np.column_stack([np.ones(len(X)), X]); b = np.zeros(Z.shape[1])
    pen = np.full(Z.shape[1], l2); pen[0] = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(Z @ b, -30, 30)))
        W = p * (1 - p)
        H = Z.T @ (Z * W[:, None]) + np.diag(pen)
        gr = Z.T @ (y - p) - pen * b
        step = np.linalg.solve(H, gr); b += step
        if np.max(np.abs(step)) < 1e-8: break
    return b

def _standardize(X, mu=None, sd=None):
    if mu is None:
        mu = np.nanmean(X, axis=0); sd = np.nanstd(X, axis=0); sd[sd == 0] = 1.0
    return np.nan_to_num((X - mu) / sd), mu, sd

# ------------------------------------------------------------------ the estimator
@dataclass
class Spec:
    oc: str
    method: str = "dr"                    # 'dr' or 'unc'
    base: str = "g-1"
    cov_spec: list = field(default_factory=list)
    emin: int = -12
    emax: int = 12
    nyt: bool = True                       # include not-yet-treated comparison units
    min_ctrl: int = 10                     # minimum comparison units for the outcome regression
    trim: float = 0.01                     # propensity trimming for comparison units

class DiD:
    def __init__(self, P: Panel, adopters: np.ndarray, controls: np.ndarray, spec: Spec, G=None, nyt_pool=None):
        """adopters: the treated units of the estimand; controls: never-treated units; nyt_pool: all adopters that
        may serve as not-yet-treated comparisons (default: adopters). Duplicates allowed (bootstrap)."""
        self.P, self.s = P, spec
        self.G = P.G if G is None else G
        self.A = np.asarray(adopters, int); self.C = np.asarray(controls, int)
        self.N = self.A if nyt_pool is None else np.asarray(nyt_pool, int)
        self.cohorts = sorted(set(int(self.G[i]) for i in self.A))
        self._cache = {}
        self._prep()

    def _prep(self):
        P, s = self.P, self.s
        self.base = {g: base_value(P, s.oc, g, s.base) for g in self.cohorts}
        self.X = {}
        self.ps = {}
        if s.method == "dr" and s.cov_spec:
            rows, lab, keys = [], [], []
            pool = np.concatenate([self.N, self.C])
            for g in self.cohorts:
                Xg = covariates(P, g, s.cov_spec); self.X[g] = Xg
                tr = self.A[self.G[self.A] == g]
                co = pool[(self.G[pool] > g + s.emax)]
                for i in tr: rows.append(Xg[i]); lab.append(1); keys.append((g, i))
                for j in co: rows.append(Xg[j]); lab.append(0); keys.append((g, j))
            Xs = np.array(rows, float)
            ok = ~np.isnan(Xs).any(axis=1)
            Z, self.mu, self.sd = _standardize(Xs[ok])
            b = _logit_fit(Z, np.array(lab, float)[ok])
            self.gamma = b
            for g in self.cohorts:
                Zg, _, _ = _standardize(self.X[g], self.mu, self.sd)
                self.ps[g] = 1 / (1 + np.exp(-np.clip(np.column_stack([np.ones(len(Zg)), Zg]) @ b, -30, 30)))

    def att_gt(self, g: int, t: int):
        """ATT(g, t) and the number of adopters used; NaN if not identified (cached)."""
        key = (g, t)
        if key not in self._cache: self._cache[key] = self._att_gt(g, t)
        return self._cache[key]

    def _att_gt(self, g: int, t: int):
        P, s, G = self.P, self.s, self.G
        ct = P.col(t)
        if ct is None: return np.nan, 0
        Yt = P.Y[s.oc][:, ct]
        dY = Yt - self.base[g]
        tr = self.A[G[self.A] == g]
        b_last = g - 1
        pool = np.concatenate([self.N, self.C]) if s.nyt else self.C
        co = pool[(G[pool] > max(t, b_last)) & (G[pool] != g)]
        tr = tr[~np.isnan(dY[tr])]; co = co[~np.isnan(dY[co])]
        if len(tr) == 0 or len(co) < 2: return np.nan, 0
        if s.method == "unc" or not s.cov_spec:
            return float(dY[tr].mean() - dY[co].mean()), len(tr)
        Xg = self.X[g]
        okc = co[~np.isnan(Xg[co]).any(axis=1)]; okt = tr[~np.isnan(Xg[tr]).any(axis=1)]
        if len(okt) == 0 or len(okc) < max(s.min_ctrl, Xg.shape[1] + 3):
            return float(dY[tr].mean() - dY[co].mean()), len(tr)
        Zc, _, _ = _standardize(Xg[okc], self.mu, self.sd); Zt, _, _ = _standardize(Xg[okt], self.mu, self.sd)
        Dc = np.column_stack([np.ones(len(okc)), Zc]); Dt = np.column_stack([np.ones(len(okt)), Zt])
        beta, *_ = np.linalg.lstsq(Dc, dY[okc], rcond=None)
        p = np.clip(self.ps[g][okc], s.trim, 1 - s.trim)
        w = p / (1 - p); w = w / w.sum()
        res_t = dY[okt] - Dt @ beta; res_c = dY[okc] - Dc @ beta
        return float(res_t.mean() - np.sum(w * res_c)), len(okt)

    def event_curve(self, cohort_set=None):
        """ATT(e) for e in [emin, emax], cohort-size weighted over cohort_set (default: all cohorts)."""
        cs = self.cohorts if cohort_set is None else [g for g in self.cohorts if g in cohort_set]
        out = {}
        for e in range(self.s.emin, self.s.emax + 1):
            num = den = 0.0
            for g in cs:
                if e == -1 and self.s.base == "g-1": continue
                a, n = self.att_gt(g, g + e)
                if n and not np.isnan(a): num += n * a; den += n
            out[e] = num / den if den else np.nan
        if self.s.base == "g-1": out[-1] = 0.0
        return out

    def event_counts(self, cohort_set=None):
        """N(e): adopters and cohorts contributing to each event-time estimate."""
        cs = self.cohorts if cohort_set is None else [g for g in self.cohorts if g in cohort_set]
        out = {}
        for e in range(self.s.emin, self.s.emax + 1):
            n_a = n_c = 0
            for g in cs:
                if e == -1 and self.s.base == "g-1": continue
                a, n = self.att_gt(g, g + e)
                if n and not np.isnan(a): n_a += n; n_c += 1
            out[e] = (n_a, n_c)
        return out

def balanced_cohorts(cohorts, a, b, i0, i1, pre=12):
    """Cohorts observed from g-pre to g+b inside the panel."""
    return [g for g in cohorts if g + b <= i1 and g - pre >= i0]

def window_mean(curve: dict, a: int, b: int):
    v = [curve[e] for e in range(a, b + 1) if e in curve and not np.isnan(curve[e])]
    return float(np.mean(v)) if v else np.nan

# ------------------------------------------------------------------ inference
def estimate_window(P, adopters, controls, spec, a, b, G=None, nyt_pool=None):
    d = DiD(P, adopters, controls, spec, G, nyt_pool)
    bal = balanced_cohorts(d.cohorts, a, b, P.i0, P.iend(spec.oc))
    if not bal: return np.nan, d, bal
    cur = d.event_curve(bal)
    return window_mean(cur, a, b), d, bal

def randomization(P, adopters, controls, spec, a, b, R=1000, seed=20261202, nyt_pool=None):
    """Permute adoption months among all adopters (cohort sizes kept); two-sided p for the window effect."""
    rng = np.random.default_rng(seed)
    A = np.asarray(adopters); N = A if nyt_pool is None else np.asarray(nyt_pool)
    actual, _, _ = estimate_window(P, A, controls, spec, a, b, nyt_pool=N)
    gvals = P.G[N].copy(); null = []
    for _ in range(R):
        G2 = P.G.copy(); G2[N] = rng.permutation(gvals)
        v, _, _ = estimate_window(P, A, controls, spec, a, b, G=G2, nyt_pool=N)
        if not np.isnan(v): null.append(v)
    null = np.array(null)
    p = float((np.sum(np.abs(null) >= abs(actual)) + 1) / (len(null) + 1)) if len(null) else np.nan
    return actual, p, null

def classify(est, ci95, ci90, sesoi, ri_p=None):
    lo95, hi95 = ci95; lo90, hi90 = ci90
    if (lo95 > 0 or hi95 < 0) and (ri_p is None or ri_p < 0.05): return "effect detected"
    if lo90 > -sesoi and hi90 < sesoi: return "ruled out at the stated size"
    return "not resolved"

def boot_p(boots):
    """Percentile-bootstrap p-values: (two-sided, one-sided for a predicted negative, one-sided for a positive)."""
    bb = boots[~np.isnan(boots)]
    if len(bb) == 0: return np.nan, np.nan, np.nan
    p_neg = float((np.sum(bb >= 0) + 1) / (len(bb) + 1)); p_pos = float((np.sum(bb <= 0) + 1) / (len(bb) + 1))
    return min(1.0, 2 * min(p_neg, p_pos)), p_neg, p_pos

def summarize(est, boots, sesoi, ri_p=None):
    bb = boots[~np.isnan(boots)]
    se = float(np.std(bb, ddof=1)) if len(bb) > 2 else np.nan
    ci95 = (float(np.percentile(bb, 2.5)), float(np.percentile(bb, 97.5))) if len(bb) else (np.nan, np.nan)
    ci90 = (float(np.percentile(bb, 5)), float(np.percentile(bb, 95))) if len(bb) else (np.nan, np.nan)
    return {"est": est, "se": se, "ci95_lo": ci95[0], "ci95_hi": ci95[1], "ci90_lo": ci90[0], "ci90_hi": ci90[1],
            "mde": 2.8 * se if se == se else np.nan, "ri_p": ri_p, "sesoi": sesoi,
            "tost_equivalent": bool(ci90[0] > -sesoi and ci90[1] < sesoi),
            "p_boot_two": boot_p(boots)[0], "p_boot_neg": boot_p(boots)[1], "p_boot_pos": boot_p(boots)[2],
            "class": classify(est, ci95, ci90, sesoi, ri_p) if not np.isnan(est) else "not tested"}

def rr_relative_magnitude(est_window, ci95, curve, a, b, mbar):
    """Relative-magnitudes bound (Rambachan and Roth 2023) with a plug-in for the largest pre-period change:
    |delta_{k+1}-delta_k| <= mbar * max_pre |delta_{s+1}-delta_s|, delta_{-1}=0, so the bias of the window mean
    is at most mbar * D * mean_{k in [a,b]} (k+1). Returns the widened 95 percent interval."""
    pre = [curve[e] for e in range(-6, 0) if e in curve and not np.isnan(curve[e])]
    D = max(abs(pre[i + 1] - pre[i]) for i in range(len(pre) - 1)) if len(pre) > 1 else np.nan
    Bias = mbar * D * np.mean([k + 1 for k in range(a, b + 1)])
    return ci95[0] - Bias, ci95[1] + Bias, D


def pretrend_wald(theta, boots, min_reps=30):
    """Joint test that the pre-period event-time effects are all zero: W = theta' S^+ theta with S the bootstrap
    covariance of the estimates (replicates with any missing value dropped); p from chi-square with df = rank(S)."""
    from scipy.stats import chi2
    th = np.asarray(theta, float); Bm = np.asarray(boots, float)
    if np.isnan(th).any() or Bm.ndim != 2: return np.nan, 0, np.nan
    Bm = Bm[~np.isnan(Bm).any(axis=1)]
    if len(Bm) < min_reps: return np.nan, 0, np.nan
    S = np.cov(Bm, rowvar=False)
    df = int(np.linalg.matrix_rank(S))
    if df == 0: return np.nan, 0, np.nan
    W = float(th @ np.linalg.pinv(S) @ th)
    return W, df, float(chi2.sf(W, df))


def matched_did(P, adopters, controls, oc, a, b, match_on, k=3, nyt_pool=None):
    """Nearest-neighbor check: each adopter is matched to the k comparison units (never-treated, or adopters not
    treated by g+b) closest on standardized monthly trajectories of the match_on series over g-12..g-1; the effect is
    the mean over adopters of the adopter's change minus the mean change of its matches, months a..b vs g-1."""
    A = np.asarray(adopters, int); N = A if nyt_pool is None else np.asarray(nyt_pool, int)
    pool = np.concatenate([N, np.asarray(controls, int)]); Y = P.Y[oc]; iend = P.iend(oc)
    effs = []
    for i in A:
        g = int(P.G[i]); cols = [P.col(t) for t in range(g - 12, g)]
        if any(c is None for c in cols) or g + b > iend: continue
        cand = pool[(P.G[pool] > g + b) & (pool != i)]
        if len(cand) < k: continue
        F = np.column_stack([P.Y[s][np.concatenate([[i], cand])][:, cols] for s in match_on])
        mu = np.nanmean(F, axis=0); sd = np.nanstd(F, axis=0); sd[(sd == 0) | np.isnan(sd)] = 1.0
        Z = np.nan_to_num((F - mu) / sd)
        dist = np.sqrt(((Z[1:] - Z[0]) ** 2).sum(axis=1)); m = cand[np.argsort(dist)[:k]]
        jb = P.col(g - 1); d_i = []; d_m = []
        for e in range(a, b + 1):
            jt = P.col(g + e)
            if jt is None: continue
            d_i.append(Y[i, jt] - Y[i, jb]); d_m.append(np.nanmean(Y[m, jt] - Y[m, jb]))
        with np.errstate(all="ignore"):
            v = np.nanmean(d_i) - np.nanmean(d_m)
        if not np.isnan(v): effs.append(v)
    return (float(np.mean(effs)) if effs else np.nan), len(effs)

def logit_cells(X, n, e, w=None, l2=1e-6, iters=60):
    """Binomial logit on aggregated cells: e successes in n trials per row, optional row weights; Newton-Raphson.
    X must include the intercept column. Returns coefficients."""
    X = np.asarray(X, float); n = np.asarray(n, float); e = np.asarray(e, float)
    w = np.ones(len(n)) if w is None else np.asarray(w, float)
    b = np.zeros(X.shape[1]); pen = np.full(X.shape[1], l2); pen[0] = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        W = w * n * p * (1 - p)
        H = X.T @ (X * W[:, None]) + np.diag(pen)
        gr = X.T @ (w * (e - n * p)) - pen * b
        step = np.linalg.solve(H, gr); b += step
        if np.max(np.abs(step)) < 1e-8: break
    return b

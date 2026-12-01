#!/usr/bin/env python3
"""Writes paper/generated.tex: every number, table body, and figure series of the manuscript.

Treatment-side numbers (registry, dates, families, sample counts) come from build/ and out/flow/. Estimates come
from --results DIR (the output of run_accepted_work.py). Without --results, every estimate is a gray placeholder,
so the manuscript compiles before the estimation run. If DIR holds a placebo code test, the manuscript carries a
visible warning on every results exhibit.
Usage: python3 -I make_exhibits.py [--results ../out/confirmatory] [--placebo-summary ../out/placebo]
"""
import argparse, csv, glob, json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("bt", os.path.join(HERE, "build_treatment.py")); _bt = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_bt)
GOV_MAP = _bt.GOVERNS
BUILD = os.path.join(HERE, "..", "build"); PAPER = os.path.join(HERE, "..", "paper")
FAM = [("ban", "Ban"), ("conditional_mandatory", "Conditional, mandatory disclosure"), ("conditional_other", "Conditional, other")]
FAMKEY = {"ban": "ban", "conditional, mandatory disclosure": "conditional_mandatory", "conditional, other": "conditional_other"}
FAMROWS = {"Conditional, mandatory disclosure": ("Conditional, mandatory", "disclosure")}
CLROWS = {"Ban minus conditional with mandatory disclosure": ("Ban minus conditional with", "mandatory disclosure"),
          "Mandatory disclosure minus other conditional": ("Mandatory disclosure minus", "other conditional")}
OUTC = [("commits", "Accepted commits"), ("contributors", "Active contributors"), ("newcomers", "Newcomers")]
WIN = ["[0,6]", "[7,12]"]; WLAB = {"[0,6]": "0 to 6", "[7,12]": "7 to 12", "[1,6]": "1 to 6", "[0,1]": "0 to 1"}
NUMW = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
PEND = r"\pend"


def f3(v, sign=True):
    if v is None or (isinstance(v, float) and np.isnan(v)): return PEND
    s = f"{v:+.3f}" if sign else f"{v:.3f}"
    return "$" + s.replace("-", "-") + "$"


def f2(v, sign=True):
    if v is None or (isinstance(v, float) and np.isnan(v)): return PEND
    return "$" + (f"{v:+.2f}" if sign else f"{v:.2f}") + "$"


def ci(lo, hi, d=2):
    if lo is None or np.isnan(lo) or np.isnan(hi): return PEND
    return f"$[{lo:+.{d}f},\\,{hi:+.{d}f}]$"


def pv(p):
    if p is None or (isinstance(p, float) and np.isnan(p)): return PEND
    return "$<0.01$" if p < 0.01 else f"${p:.2f}$"


def day(d):
    return f"{MONTHS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}"


def month(m):
    return f"{MONTHS[int(m[5:7]) - 1]} {m[:4]}"


def tex(s):
    return str(s).replace("\\", "/").replace("_", r"\_").replace("&", r"\&").replace("#", r"\#").replace("%", r"\%")


CLASS = {"effect detected": "Detected", "ruled out at the stated size": "Ruled out", "not resolved": "Not resolved", "not tested": "Not tested",
         "not estimated": "Not estimated"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=None); ap.add_argument("--placebo-summary", default=os.path.join(HERE, "..", "out", "placebo"))
    ap.add_argument("--flow", default=os.path.join(HERE, "..", "out", "flow"))
    ap.add_argument("--out", default=os.path.join(PAPER, "generated.tex"))
    args = ap.parse_args()
    T = pd.read_csv(os.path.join(BUILD, "treatment_A.csv"), dtype=str).fillna("")
    I = pd.read_csv(os.path.join(BUILD, "items_A.csv"), dtype=str).fillna("")
    J = json.load(open(os.path.join(BUILD, "treatment_A.json")))
    F = json.load(open(os.path.join(args.flow, "sample.json")))
    F0 = F                                   # sample counts on the dates of the registry, whatever --results holds
    coh = pd.read_csv(os.path.join(args.flow, "cohorts.csv"))
    R = args.results; info = json.load(open(os.path.join(R, "run_info.json"))) if R else {}
    placebo = bool(info.get("dry_run"))
    if R:      # results carry their own sample counts and cohorts
        F = json.load(open(os.path.join(R, "sample.json"))); coh = pd.read_csv(os.path.join(R, "cohorts.csv"))
    L = []
    def mac(name, val): L.append(f"\\newcommand{{\\{name}}}{{{val}}}")
    def body(name, rows): L.append(f"\\newcommand{{\\{name}}}{{%\n" + "\n".join(rows) + "}")

    # ------------------------------------------------------------ status of the results
    if not R: note = "Estimates enter with the run on the adjudicated codes."
    elif placebo: note = r"\textbf{Placebo run on repositories without a rule. These numbers are not results.}"
    else: note = ""
    mac("ResultsNote", note); mac("ResultsState", "pending" if not R else ("placebo" if placebo else "final"))
    mac("CodesState", "adjudicated" if J["adjudicated"] else "first coder")

    # ------------------------------------------------------------ registry and dating (treatment side)
    Tf = T[T.family.isin(FAMKEY)]
    mac("nRegistry", len(T)); mac("nRegistryFam", len(Tf)); mac("nItemsRule", J["items_rule_stating"])
    mac("nItemsDayChanged", J["items_day_changed"]); mac("nItemsMonthChanged", J["items_month_changed"])
    mac("nItemsMovedThirty", J["items_moved_30_days_or_more"]); mac("nReposMonthChanged", J["repos_month_changed"])
    mac("nOutsideRepo", int((~T.family.isin(FAMKEY)).sum()))
    for k, lab in (("ban", "Ban"), ("conditional, mandatory disclosure", "CondMand"), ("conditional, other", "CondOther")):
        mac(f"nReg{lab}", int((T.family == k).sum()))
    for y, lab in (("2023", "TwentyThree"), ("2024", "TwentyFour"), ("2025", "TwentyFive"), ("2026", "TwentySix")):
        mac(f"nRegYear{lab}", int((Tf.adoption_day.str[:4] == y).sum()))
    mac("FirstAdoption", day(Tf.adoption_day.min())); mac("LastAdoption", day(Tf.adoption_day.max()))
    mac("FirstAdoptionMonth", month(Tf.adoption_day.min())); mac("LastAdoptionMonth", month(Tf.adoption_day.max()))
    ag = F0.get("agent_accounts", {})
    mac("nAgentRepos", ag.get("repositories_with_agent_accounts", PEND)); mac("nPanelRepos", ag.get("repositories", PEND))
    mac("pAgentAuthorMonths", f"{100 * ag['agent_author_months'] / ag['author_months']:.2f}" if ag else PEND)
    mac("nChangedLater", F0.get("content_changed_later_adopters", PEND))
    onset_m = Tf[(Tf.onset_day != "") & (Tf.onset_day.str[:7] < Tf.adoption_month)]
    mac("nOnsetEarlierMonth", len(onset_m)); mac("nInherited", int((Tf.inherited == "1").sum()))
    lag = I[I.commit_day != ""].copy()
    lag["d"] = (pd.to_datetime(lag.day) - pd.to_datetime(lag.commit_day)).dt.days
    mac("nItemsDated", len(lag)); mac("nLandSameDay", int((lag.d <= 1).sum())); mac("nLandWeek", int(((lag.d > 1) & (lag.d <= 7)).sum()))
    mac("nLandMonth", int(((lag.d > 7) & (lag.d <= 30)).sum())); mac("nLandLater", int((lag.d > 30).sum()))
    mac("MaxLandLag", int(lag.d.max()))
    # landing lag of the introducing commits and agent-instruction files whose first rule came later (dating audit)
    LA = pd.read_csv("/home/claude/work/rebuild/coding/landing_audit.csv", dtype=str).fillna("")
    LA = LA[(LA.relevant == "1") & (LA.gap_days != "") & (LA.landing_day != "")]
    _lc = "/home/claude/work/rebuild/coding/freeze_A4/landing_check_new_items.csv"
    if os.path.exists(_lc):   # artifacts added at the final scan, checked on the first-parent history the same way
        LA = pd.concat([LA, pd.read_csv(_lc, dtype=str).fillna("")], ignore_index=True)
    gap = LA.gap_days.astype(float)
    mac("nLandItems", len(LA)); mac("nLandWithinDay", int((gap <= 1).sum())); mac("nLandTwoToSeven", int(((gap > 1) & (gap <= 7)).sum()))
    mac("nLandEightToThirty", int(((gap > 7) & (gap <= 30)).sum())); mac("nLandMonthPlus", int((gap > 30).sum()))
    mac("nLandLateShare", f"{100 * float((gap > 7).mean()):.0f}"); mac("nLandLongest", int(gap.max()))
    DC = pd.read_csv("/home/claude/work/rebuild/coding/date_corrections.csv", dtype=str).fillna("")
    A4 = "/home/claude/work/rebuild/coding/freeze_A4/date_corrections_A4.csv"     # freeze corrections override the audit
    if os.path.exists(A4):
        a4 = pd.read_csv(A4, dtype=str).fillna("").set_index("id")
        DC["basis"] = [a4.basis.get(i, b) for i, b in zip(DC.id, DC.basis)]
    mac("nAgentLater", int((DC.basis == "first rule in the file").sum())); mac("nAgentItems", int((DC.locus == "agent").sum()))
    mac("nDatePending", int(DC.basis.str.startswith("pending").sum()))
    # registry refresh at the freeze: new items R01 to R13
    Rr = I[I.id.str.startswith("R")]
    first_item = {}
    for _, x in I.sort_values(["day", "id"]).iterrows():
        for tgt in GOV_MAP.get(x.repo, [x.repo]): first_item.setdefault(tgt, x.id)
    has_old = {tgt for _, x in I[~I.id.str.startswith("R")].iterrows() for tgt in GOV_MAP.get(x.repo, [x.repo])}
    mac("nRefreshItems", len(Rr))
    mac("nRefreshMoved", sum(1 for tgt, i in first_item.items() if i.startswith("R") and tgt in has_old and tgt in set(T.repo)))
    _nh = int(T.repo.isin(["simdjson/simdjson", "php/php-src", "antiwork/gumroad"]).sum())
    mac("nHoraAdopters", NUMW[_nh])
    mac("HoraAdoptersClause", "all three comparison repositories entered as adopters" if _nh == 3 else
        "none of the three comparison repositories entered as an adopter" if _nh == 0 else
        f"{NUMW[_nh]} of the three comparison repositories entered as {'an adopter' if _nh == 1 else 'adopters'}")
    agj = os.path.join(HERE, "..", "freeze", "agreement.json")
    if os.path.exists(agj): n_sec = json.load(open(agj))["rows"]
    else:
        from openpyxl import load_workbook
        n_sec = sum(1 for r in load_workbook(os.path.join(HERE, "..", "freeze", "second_coder_dec2", "coding_sheet_family.xlsx"))["Coding"].iter_rows(min_row=2, values_only=True) if r and r[0])
    mac("nSecondItems", n_sec)
    if os.path.exists(agj):
        ag2 = json.load(open(agj))
        # alpha is not defined when both coders used a single category (expected disagreement zero); adjudication.py reports 1.0 then
        _rel_na = False
        _ret = os.path.join(HERE, "..", "freeze", "second_coder_returned.xlsx")
        if os.path.exists(_ret) and ag2["agree"]["policy_relevant"] == ag2["pairs"]["policy_relevant"]:
            from openpyxl import load_workbook as _lw
            _rv = {str(r[7]) for r in _lw(_ret, data_only=True)["Coding"].iter_rows(min_row=2, values_only=True) if r and r[0]}
            _rel_na = len(_rv) == 1
        for lab, d in (("Rel", "policy_relevant"), ("Stance", "deontic"), ("Disc", "disclosure")):
            n_ = ag2["pairs"][d]; mac(f"{lab}N", n_); mac(f"{lab}Agree", f"{100 * ag2['agree'][d] / max(n_, 1):.0f}")
            mac(f"{lab}Alpha", "n/a" if (lab == "Rel" and _rel_na) else f"{ag2['alpha'][d]:.2f}")
        fa = ag2.get("family", {}); mac("FamN", fa.get("repositories", PEND))
        mac("FamAgree", f"{100 * fa['agree'] / max(fa['repositories'], 1):.0f}" if fa else PEND); mac("FamAlpha", f"{fa['alpha']:.2f}" if fa else PEND)
        mac("nDisagreements", ag2["rows_with_disagreement"])
    else:
        for lab in ("Rel", "Stance", "Disc", "Fam"):
            for s in ("N", "Agree", "Alpha"): mac(f"{lab}{s}", PEND)
        mac("nDisagreements", PEND)
    fz_t = os.path.join(HERE, "..", "freeze", "build_freeze", "treatment_A.csv")
    if J["adjudicated"] and os.path.exists(fz_t):
        T1 = pd.read_csv(fz_t, dtype=str).fillna("").set_index("repo")
        mac("nFamChanged", int(sum(1 for _, r in T.iterrows() if r.repo in T1.index and T1.loc[r.repo, "family"] != r.family)))
    else:
        mac("nFamChanged", PEND)
    # content of the first rule, by family (Table 3)
    rows = []
    dims = [("exceptions", "Narrow exceptions to the ban"), ("mand", "Disclosure mandatory"), ("sanction", "Sanction stated"),
            ("human_accountability", "Human accountability or review required"), ("autonomous_ban", "Autonomous agents barred"),
            ("beyond_code", "Covers issues, reviews, or text beyond code"), ("with_template_or_trailer", "Template field or commit trailer at adoption"),
            ("inherited", "Rule set by the organization"), ("content_changed_later", "Content changed after adoption")]
    Tf = Tf.assign(mand=(Tf.disclosure == "mandatory").astype(int).astype(str))
    n_f = {k: int((Tf.family == f).sum()) for f, k in FAMKEY.items()}
    rows.append("Repositories & " + " & ".join(str(n_f[k]) for k, _ in FAM) + f" & {len(Tf)} \\\\\n\\midrule")
    for col, lab in dims:
        cells = []
        for f, k in FAMKEY.items():
            v = int((Tf[Tf.family == f][col] == "1").sum())
            cells.append(f"{v} ({100 * v / max(n_f[k], 1):.0f})")
        v = int((Tf[col] == "1").sum())
        rows.append(f"{lab} & " + " & ".join(cells) + f" & {v} ({100 * v / len(Tf):.0f}) \\\\")
    body("TabContentBody", rows)
    pct = lambda fam, col: f"{100 * float((Tf[Tf.family == fam][col] == '1').mean()):.0f}"
    mac("pBanMand", pct("ban", "mand")); mac("pBanExceptions", pct("ban", "exceptions"))
    mac("pMandTemplate", pct("conditional, mandatory disclosure", "with_template_or_trailer"))
    mac("pBanTemplate", pct("ban", "with_template_or_trailer")); mac("pOtherTemplate", pct("conditional, other", "with_template_or_trailer"))
    # registry descriptions in Sections 2.1, 5.1, 6.1, and 7, generated so that they follow the codes (first or adjudicated)
    def approx(p, of="in"):
        fr = [(1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (1, 5), (2, 5), (3, 5), (4, 5), (3, 10), (7, 10), (9, 10)]
        a, b = min(fr, key=lambda f: (abs(p - f[0] / f[1]), f[1]))
        return "about half" if (a, b) == (1, 2) else f"about {NUMW[a]} {of} {NUMW[b]}"
    yr = Tf.adoption_day.str[:4]
    early = Tf[yr <= "2025"]; late = Tf[yr == "2026"]
    mac("nFirstThroughTwentyFive", len(early)); mac("nNonMandThroughTwentyFive", int((early.family != "conditional, mandatory disclosure").sum()))
    n26 = {f: int((late.family == f).sum()) for f in FAMKEY}
    mac("nMandTwentySix", n26["conditional, mandatory disclosure"])
    rival = max(("ban", "conditional, other"), key=lambda f: n26[f]); rname = {"ban": "bans", "conditional, other": "other conditional rules"}[rival]
    dm = n26["conditional, mandatory disclosure"] - n26[rival]
    mac("MandTwentySixComparison", "more than any other family" if dm > 4 else
        f"about as many as {rname} ({n26[rival]})" if dm >= -4 else f"fewer than {rname} ({n26[rival]})")
    s26 = len(late) / max(len(Tf), 1)
    mac("ShareTwentySixWords", ("about half of the adopters" if approx(s26) == "about half" else approx(s26) + " adopters"))
    cond = Tf[Tf.family.str.startswith("conditional")]
    mac("CondAccountWords", approx(float((cond.human_accountability == "1").mean()), "of"))
    sp = [100 * float((Tf[Tf.family == f].sanction == "1").mean()) for f in FAMKEY]
    mac("pSanctionMin", f"{min(sp):.0f}"); mac("pSanctionMax", f"{max(sp):.0f}")
    mand_all = int((Tf.family == "conditional, mandatory disclosure").sum())
    if n26["conditional, mandatory disclosure"] <= 0.6 * mand_all:
        print("CHECK: Section 7 says the adopters of 2026 include most rules with mandatory disclosure;",
              n26["conditional, mandatory disclosure"], "of", mand_all)
    if len(early) and (early.family != "conditional, mandatory disclosure").mean() <= 0.6:
        print("CHECK: Section 2.1 says bans and other conditional rules made up most first rules through 2025")
    import json as _j
    _items = [_j.loads(l) for l in open("/home/claude/work/rebuild/coding/packet/items_v1_frozen.jsonl")]
    mac("nCandItems", len(_items)); mac("nCandRepos", len(set(i["repo"] for i in _items)))
    mac("nRuleItems", J["items_rule_stating"] + len(J["items_without_any_date"]))
    # adoption timeline (Fig. 1): cumulative adoptions by family and month
    months = pd.period_range("2023-01", max(Tf.adoption_month.max(), "2026-10"), freq="M").strftime("%Y-%m")
    for f, k in FAMKEY.items():
        c = Tf[Tf.family == f].groupby("adoption_month").size().reindex(months, fill_value=0).cumsum()
        L.append(f"\\newcommand{{\\Timeline{ {'ban': 'Ban', 'conditional_mandatory': 'CondMand', 'conditional_other': 'CondOther'}[k] }}}{{" +
                 " ".join(f"({m}-15,{v})" for m, v in c.items()) + "}")
    # registry table (Appendix A)
    rows = []
    FL = {"ban": "Ban", "conditional, mandatory disclosure": "Cond., disclosure", "conditional, other": "Cond., other",
          "offrepo": "Outside repository", "closed_intake": "Intake closed"}
    for _, r in T.sort_values(["adoption_day", "repo"]).iterrows():
        it = I[I.id == r.first_id].iloc[0]
        rows.append(f"\\texttt{{{tex(r.repo).replace('/', '/\\allowbreak ')}}} & {r.adoption_day} & {FL[r.family]} & {tex(it.artifact).capitalize()} & \\texttt{{{it.commit[:7]}}} \\\\")
    body("TabRegistryBody", rows)

    # ------------------------------------------------------------ sample flow
    mac("PanelEnd", month(F["panel_end"])); mac("nNotInPanel", len(F["not_in_panel"]))
    mac("nAdoptersPanel", F["adopters_in_panel"]); mac("nAdoptAfterEnd", F["adopters_adopting_after_panel_end"])
    mac("nAdopters", F["adopters_active"]); mac("nInactive", F["adopters_in_panel"] - F["adopters_adopting_after_panel_end"] - F["adopters_active"])
    mac("nNeverPanel", F["never_treated_in_panel"]); mac("nNever", F["never_treated_active"]); mac("nCohorts", F["cohorts_active"])
    for k, lab in (("ban", "Ban"), ("conditional_mandatory", "CondMand"), ("conditional_other", "CondOther")):
        mac(f"n{lab}", F["by_family_active"][k]); mac(f"nShort{lab}", F["balanced"]["[0,6]"][k]); mac(f"nLong{lab}", F["balanced"]["[7,12]"][k])
    mac("nShort", F["balanced"]["[0,6]"]["pooled"]); mac("nLong", F["balanced"]["[7,12]"]["pooled"])
    lm = int(F["balanced"]["[7,12]"]["conditional_mandatory"]); lw = NUMW[lm] if lm < len(NUMW) else str(lm)
    mac("LongMandClause", "none of them with a rule that makes disclosure mandatory" if lm == 0 else
        f"only {lw} of them with a rule that makes disclosure mandatory" if lm <= 10 else f"{lm} of them with a rule that makes disclosure mandatory")
    mac("LongMandSentence", "The window of months 7 to 12 contains no rule with mandatory disclosure, the family that grew fastest in 2026, so nothing in this study speaks to its longer-run consequences." if lm == 0 else
        f"The window of months 7 to 12 contains only {lw} {'rule' if lm == 1 else 'rules'} with mandatory disclosure, the family that grew fastest in 2026, so the study says little about its longer-run consequences." if lm <= 5 else
        f"The window of months 7 to 12 contains {lw} rules with mandatory disclosure, the family that grew fastest in 2026, so its longer-run estimates are the least precise of the study.")
    mac("nMailing", F["mailing_list_or_mirror_adopters"])
    for y, lab in (("2023", "TwentyThree"), ("2024", "TwentyFour"), ("2025", "TwentyFive"), ("2026", "TwentySix")):
        mac(f"nYear{lab}", F["adoption_year_active"][y])
    rows = []
    for _, r in coh.iterrows():
        g = lambda k: int(r[k]) if k in coh.columns else 0
        rows.append(f"{month(r['month'])} & {g('ban')} & {g('conditional_mandatory')} & {g('conditional_other')} & "
                    f"{g('ban') + g('conditional_mandatory') + g('conditional_other')} & {int(r['months_after'])} \\\\")
    body("TabCohortsBody", rows)

    # ------------------------------------------------------------ estimates
    E = pd.read_csv(os.path.join(R, "estimates.csv")) if R else None
    def cell(tag, c, oc, w, method="dr"):
        if E is None: return None
        q = E[(E.tag == tag) & (E.cell == c) & (E.outcome == oc) & (E.window == w) & (E.method == method)]
        return q.iloc[0] if len(q) else None
    def nb(c, w):   # adopters behind a balanced window (known before estimation)
        return F["balanced"][w].get(c, 0)
    rows = []
    for oc, lab in OUTC + [("reverted", "Share reverted in 90 days")]:
        for j, w in enumerate(WIN):
            r = cell("main", "pooled", oc, w)
            first = f"{lab}" if j == 0 else ""
            if r is None:
                rows.append(f"{first} & {WLAB[w]} & {nb('pooled', w) if oc != 'reverted' else PEND} & {PEND} & {PEND} & {PEND} & {PEND} & {PEND} & {PEND} \\\\")
            else:
                cls = CLASS.get(r["class"], r["class"]) if oc != "reverted" or r["class"] == "effect detected" else ("Not resolved" if r["class"] != "not tested" else "Not tested")
                k = 100.0 if oc == "reverted" else 1.0        # the reverted share is shown in percentage points
                est_s = f2(k * r.est) if oc == "reverted" else f3(r.est)
                rows.append(f"{first} & {WLAB[w]} & {int(r.n_balanced)} & {est_s} & {ci(k * r.ci95_lo, k * r.ci95_hi)} & "
                            f"{f2(k * r.mde, False)} & {pv(r.ri_p)} & {pv(r.pretrend_p)} & {cls} \\\\")
        if oc != "reverted": rows.append("\\addlinespace")
    body("TabMainBody", rows)
    rows = []
    for w in WIN:
        rows.append(f"\\multicolumn{{7}}{{l}}{{\\textit{{Months {WLAB[w]} after adoption}}}} \\\\")
        for k, flab in FAM:
            for j, (oc, lab) in enumerate(OUTC):
                r = cell("main", k, oc, w)
                parts = FAMROWS.get(flab, (flab,))            # a long family name continues in the next row
                first = parts[j] if j < len(parts) else ""
                if r is None or (isinstance(r.est, float) and np.isnan(r.est)):
                    n_ = nb(k, w)
                    fill = PEND if (R is None and n_ >= 3) else "--"
                    rows.append(f"{first} & {lab} & {n_} & {fill} & {fill} & {fill} & {fill if fill == PEND else 'Not estimated'} \\\\")
                else:
                    rows.append(f"{first} & {lab} & {int(r.n_balanced)} & {f3(r.est)} & {ci(r.ci95_lo, r.ci95_hi)} & {f2(r.mde, False)} & {CLASS.get(r['class'], r['class'])} \\\\")
        rows.append("\\addlinespace")
    body("TabFamilyBody", rows[:-1])
    Cn = pd.read_csv(os.path.join(R, "contrasts.csv")) if R else None
    rows = []
    CL = {"ban - conditional": "Ban minus conditional", "ban - conditional_mandatory": "Ban minus conditional with mandatory disclosure",
          "conditional_mandatory - conditional_other": "Mandatory disclosure minus other conditional"}
    for cn, lab in CL.items():
        parts = CLROWS.get(lab, (lab,))
        for j, (oc, olab) in enumerate(OUTC):
            first = parts[j] if j < len(parts) else ""
            q = Cn[(Cn.contrast == cn) & (Cn.outcome == oc) & (Cn.window == "[0,6]")] if Cn is not None else []
            if len(q) == 0: rows.append(f"{first} & {olab} & {PEND if R is None else '--'} & {PEND if R is None else '--'} & {PEND if R is None else '--'} & {PEND if R is None else 'Not estimated'} \\\\")
            else:
                r = q.iloc[0]; rows.append(f"{first} & {olab} & {f3(r.est)} & {ci(r.ci95_lo, r.ci95_hi)} & {pv(r.ri_p)} & {CLASS.get(r['class'], r['class'])} \\\\")
    body("TabContrastBody", rows)
    # secondary: incumbent exit, hazard
    S = pd.read_csv(os.path.join(R, "secondary.csv")) if R else None
    rows = []
    for k, lab in (("pooled", "All adopters"), ("ban", "Ban"), ("conditional", "Conditional"), ("ban - conditional", "Ban minus conditional"),
                   ("pooled, accounts of AI coding agents removed", "All, no agent accounts")):
        q = S[(S.analysis == "incumbent exit") & (S.cell == k)] if S is not None else []
        if k == "ban - conditional": rows.append("\\addlinespace")
        if len(q) == 0 or "est" not in q or np.isnan(q.iloc[0].est):
            fill = PEND if R is None else "--"
            rows.append(f"{lab} & {fill} & {fill} & {fill} & {fill} & {fill} & {fill} & {PEND if R is None else 'Not estimated'} \\\\")
        else:
            r = q.iloc[0]; cnt = lambda v: "" if pd.isna(v) else f"{int(v):,}".replace(",", "{,}")
            rows.append(f"{lab} & {cnt(r.n_adopters)} & {cnt(r.incumbents_post)} & {cnt(r.exits_post)} & {f3(r.est)} & {ci(r.ci95_lo, r.ci95_hi)} & {pv(r.ri_p)} & {CLASS.get(r['class'], r['class'])} \\\\")
    body("TabExitBody", rows)
    rows = []
    HL = [("activity", "Accepted commits, months $t-3$ to $t-1$ (log)"), ("growth", "Change in accepted commits over the prior quarter"),
          ("newcomers", "Newcomers, months $t-3$ to $t-1$ (log)"), ("capacity", "Core contributors, month $t-1$ (log)"),
          ("peer", "Peer exposure, month $t-1$"), ("peer (from 2026)", "Peer exposure, months from January 2026"),
          ("org", "Organization sets rules for its repositories")]
    for k, lab in HL:
        q = S[(S.analysis == "adoption hazard") & (S.cell == k)] if S is not None else []
        if len(q) == 0 or np.isnan(q.iloc[0].est): rows.append(f"{lab} & {PEND} & {PEND} \\\\")
        else: r = q.iloc[0]; rows.append(f"{lab} & {f3(r.est)} & {ci(r.ci95_lo, r.ci95_hi)} \\\\")
    body("TabHazardBody", rows)
    if S is not None and (S.analysis == "adoption hazard").any():
        q = S[S.analysis == "adoption hazard"].iloc[0]; mac("nHazardEvents", int(q.n_adopters)); mac("nHazardRows", f"{int(q.incumbents_post):,}".replace(",", "{,}"))
    else: mac("nHazardEvents", PEND); mac("nHazardRows", PEND)
    # balance
    Bq = pd.read_csv(os.path.join(R, "balance.csv")) if R else None
    rows = []
    for g, lab in (("adopters", "Adopters"), ("never treated", "Never treated"), ("ban", "\\quad Ban"), ("conditional_mandatory", "\\quad Conditional, mandatory disclosure"),
                   ("conditional_other", "\\quad Conditional, other")):
        if Bq is None:
            n_ = {"adopters": F["adopters_active"], "never treated": F["never_treated_active"]}.get(g, F["by_family_active"].get(g, 0))
            rows.append(f"{lab} & {n_} & {PEND} & {PEND} & {PEND} & {PEND} & {PEND} \\\\")
        else:
            q = Bq[Bq.group == g].set_index("measure")
            mm = lambda k: f"{q.loc[k, 'mean']:.1f} ({q.loc[k, 'median']:.1f})"
            rows.append(f"{lab} & {int(q.loc['commits', 'n'])} & {mm('commits')} & {mm('contributors')} & {mm('newcomers')} & {mm('CAP')} & {q.loc['months_observed', 'mean']:.0f} \\\\")
        if g == "never treated": rows.append("\\addlinespace")
    body("TabBalanceBody", rows)
    # robustness
    Rb = pd.read_csv(os.path.join(R, "robustness.csv"), dtype=str).fillna("") if R else None
    def rob_rows(w, checks):
        out = []
        for ck, lab in checks:
            cells = []
            for oc, _ in OUTC:
                q = Rb[(Rb.check.str.startswith(ck)) & (Rb.outcome == oc) & (Rb.window == w)] if Rb is not None else []
                if len(q) == 0: cells.append(PEND if Rb is None else "--")
                else:
                    v = q.iloc[0].est
                    if "/" in v: a, b = [float(x) for x in v.split("/")]; cells.append(f"$[{a:+.2f},\\,{b:+.2f}]$")
                    else: cells.append(f3(float(v)) if v not in ("", "nan") else "--")
            out.append(f"{lab} & " + " & ".join(cells) + " \\\\")
        return out
    CH = [("never-treated comparison only", "Never-treated comparison only"), ("unconditional estimator", "Unconditional estimator"),
          ("matched on trajectories", "Three nearest pre-adoption trajectories"), ("without AI-tool products", "Without AI-tool products and automation-dominated projects"),
          ("without mailing-list projects", "Without mailing-list projects and mirrors"), ("without rules inherited", "Without rules set by an organization"),
          ("without adopters whose rule changed content later", "Without adopters whose rule changed content later"),
          ("accounts of AI coding agents removed", "Accounts of AI coding agents not counted as people"),
          ("onset month", "Onset month as the event"), ("month of the introducing commit", "Month of the introducing commit as the event"),
          ("clean core", "Artifacts coded alike by both coders"), ("earlier sample and event months", "Units and dates of an earlier registry, unconditional")]
    rows = ["\\multicolumn{4}{l}{\\textit{Months 0 to 6 after adoption}} \\\\"] + rob_rows("[0,6]", CH)
    rows += rob_rows("[1,6]", [("month of adoption dropped", "Month of adoption dropped (months 1 to 6)")])
    rows += rob_rows("[0,6]", [("fixed composition", "Fixed composition, months $-6$ to 6"), ("counts relative to the pre-adoption mean", "Counts relative to the pre-adoption mean (proportion)"), ("inverse hyperbolic sine", "Inverse hyperbolic sine transform"),
                               ("leave one project out", "Leave one project out, range"), ("leave one cohort out", "Leave one cohort out, range"),
                               ("organization-clustered", "Organization-clustered 95 percent interval")])
    rows += rob_rows("[0,1]", [("from onset to formal adoption", "From onset to formal adoption (months 0 and 1 after onset)")])
    rows += ["\\addlinespace", "\\multicolumn{4}{l}{\\textit{Months 7 to 12 after adoption}} \\\\"] + rob_rows("[7,12]", CH[:10])
    body("TabRobustBody", rows)
    BL = [("baseline g-1", "Month before adoption ($g-1$, reported)"), ("baseline mean3", "Mean of months $g-3$ to $g-1$"),
          ("baseline g-2", "Month $g-2$"), ("baseline g-4", "Month $g-4$"), ("baseline preslump", "Mean of months $g-12$ to $g-7$")]
    rows = ["\\multicolumn{4}{l}{\\textit{Months 0 to 6 after adoption}} \\\\"] + rob_rows("[0,6]", BL) + \
           ["\\addlinespace", "\\multicolumn{4}{l}{\\textit{Months 7 to 12 after adoption}} \\\\"] + rob_rows("[7,12]", BL)
    body("TabBaselineBody", rows)
    rows = []
    for oc, lab in OUTC:
        for j, w in enumerate(WIN):
            r = cell("main", "pooled", oc, w); first = lab if j == 0 else ""
            if r is None: rows.append(f"{first} & {WLAB[w]} & {PEND} & {PEND} & {PEND} & {PEND} \\\\")
            else: rows.append(f"{first} & {WLAB[w]} & {ci(r.ci95_lo, r.ci95_hi)} & {ci(r['rr_M0.5_lo'], r['rr_M0.5_hi'])} & {ci(r.rr_M1_lo, r.rr_M1_hi)} & {ci(r.rr_M2_lo, r.rr_M2_hi)} \\\\")
    body("TabBoundsBody", rows)
    rows = []
    for k, lab in (("adopted_before_2026", "Adopted before 2026"), ("adopted_in_2026", "Adopted in 2026")):
        for j, (oc, olab) in enumerate(OUTC):
            r = cell("period", k, oc, "[0,6]"); first = lab if j == 0 else ""
            if r is None: rows.append(f"{first} & {olab} & {PEND} & {PEND} & {PEND} & {PEND} \\\\")
            else: rows.append(f"{first} & {olab} & {int(r.n_balanced)} & {f3(r.pre_mean)} & {f3(r.est)} & {ci(r.ci95_lo, r.ci95_hi)} \\\\")
    body("TabPeriodBody", rows)
    rows = []
    for oc, lab in (("contributors_core", "Core"), ("contributors_peripheral", "Peripheral")):
        for j, w in enumerate(WIN):
            r = cell("position", "pooled", oc, w); first = lab if j == 0 else ""
            if r is None: rows.append(f"{first} & {WLAB[w]} & {nb('pooled', w)} & {PEND} & {PEND} & {PEND} & {PEND} & {PEND} \\\\")
            elif np.isnan(r.est): rows.append(f"{first} & {WLAB[w]} & {int(r.n_balanced)} & -- & -- & -- & -- & Not estimated \\\\")
            else: rows.append(f"{first} & {WLAB[w]} & {int(r.n_balanced)} & {f3(r.est)} & {ci(r.ci95_lo, r.ci95_hi)} & {f2(r.mde, False)} & {pv(r.ri_p)} & {CLASS.get(r['class'], r['class'])} \\\\")
    body("TabPositionBody", rows)
    # event-study series (Figs. 3 and 4)
    K = pd.read_csv(os.path.join(R, "curves.csv")) if R else None
    for k, klab in [("pooled", "Pooled")] + [(a, {"ban": "Ban", "conditional_mandatory": "CondMand", "conditional_other": "CondOther"}[a]) for a, _ in FAM]:
        for oc, olab in (("commits", "Commits"), ("contributors", "Contributors"), ("newcomers", "Newcomers")):
            q = K[(K.tag == "main") & (K.cell == k) & (K.outcome == oc) & (K.method == "dr")].sort_values("e") if K is not None else []
            if len(q) == 0:
                for s in ("Att", "Lo", "Hi", "Fix"): mac(f"Ev{klab}{olab}{s}", "")
                continue
            ok = q[q.n_adopters > 0]
            pts = lambda col: " ".join(f"({int(e)},{v:.4f})" for e, v in zip(ok.e, ok[col]) if not np.isnan(v))
            mac(f"Ev{klab}{olab}Att", " ".join(f"({int(e)},{v:.4f})" for e, v in zip(q.e, q.att) if not np.isnan(v)))
            mac(f"Ev{klab}{olab}Lo", pts("lo95")); mac(f"Ev{klab}{olab}Hi", pts("hi95"))
            mac(f"Ev{klab}{olab}Fix", " ".join(f"({int(e)},{v:.4f})" for e, v in zip(q.e, q.att_fixed_composition) if not np.isnan(v)))
    if K is not None:
        q = K[(K.tag == "main") & (K.cell == "pooled") & (K.outcome == "commits") & (K.method == "dr")].set_index("e")
        mac("EvCountsText", ", ".join(str(int(q.loc[e, "n_adopters"])) for e in (-12, -9, -6, -3, 0, 3, 6, 9, 12)))
    else: mac("EvCountsText", "\\pending{counts from the estimation run}")

    # ------------------------------------------------------------ text macros for the results prose
    # \R<cell><outcome><window><field>: cell Pool, Ban, Mand, Other, Cond; outcome Commits, Contrib, Newc, Rev; window Short, Long;
    # field Est (log points or, for the reverted share, percentage points), Pct (percent change), Lo, Hi (95 percent interval in the
    # unit of Est), PctLo, PctHi, Class (lower case, as in the ledger), N (adopters in the balanced window), MDE. Pending until the run.
    import math as _m
    CL = {"pooled": "Pool", "ban": "Ban", "conditional_mandatory": "Mand", "conditional_other": "Other", "conditional": "Cond"}
    OL = {"commits": "Commits", "contributors": "Contrib", "newcomers": "Newc", "reverted": "Rev",
          "contributors_core": "Core", "contributors_peripheral": "Periph"}
    WL = {"[0,6]": "Short", "[7,12]": "Long"}
    sgn = lambda v, d: ("$" + f"{v:+.{d}f}".replace("-", "-") + "$")
    def pctv(v): return 100 * (_m.exp(v) - 1)
    for c, cl in CL.items():
        for oc, ol in OL.items():
            for w, wl in WL.items():
                if oc.startswith("contributors_") and c != "pooled": continue
                r = cell("position" if oc.startswith("contributors_") else "main", c, oc, w)
                base = f"R{cl}{ol}{wl}"
                if r is None or (isinstance(r.est, float) and np.isnan(r.est)):
                    for fld in ("Est", "Pct", "Lo", "Hi", "PctLo", "PctHi", "MDE", "Pre", "RI"): mac(base + fld, PEND if r is None else "--")
                    mac(base + "Class", PEND if r is None else "not estimated"); mac(base + "N", PEND if r is None else int(r.n_balanced))
                    continue
                k = 100.0 if oc == "reverted" else 1.0
                d = 2
                mac(base + "Est", sgn(k * r.est, d)); mac(base + "Lo", sgn(k * r.ci95_lo, d)); mac(base + "Hi", sgn(k * r.ci95_hi, d))
                mac(base + "MDE", f"{k * r.mde:.{d}f}")
                if oc == "reverted":
                    for fld in ("Pct", "PctLo", "PctHi"): mac(base + fld, "")
                else:
                    mac(base + "Pct", sgn(pctv(r.est), 0)); mac(base + "PctLo", sgn(pctv(r.ci95_lo), 0)); mac(base + "PctHi", sgn(pctv(r.ci95_hi), 0))
                mac(base + "Class", r["class"]); mac(base + "N", int(r.n_balanced))
                mac(base + "Pre", f"{r.pretrend_p:.2f}" if pd.notna(r.pretrend_p) else "--")
                mac(base + "RI", f"{r.ri_p:.3f}" if pd.notna(r.ri_p) else "--")
    # incumbent exit (pooled and by family) and the class counts of the ledger
    Sx = pd.read_csv(os.path.join(R, "secondary.csv")) if R else None
    for c, cl in (("pooled", "Pool"), ("ban", "Ban"), ("conditional", "Cond")):
        q = Sx[(Sx.analysis == "incumbent exit") & (Sx.cell == c)] if Sx is not None else []
        if Sx is None or not len(q):
            for fld in ("Est", "Lo", "Hi", "Class"): mac(f"RExit{cl}{fld}", PEND)
            continue
        q = q.iloc[0]
        mac(f"RExit{cl}Est", sgn(q.est, 2)); mac(f"RExit{cl}Lo", sgn(q.ci95_lo, 2)); mac(f"RExit{cl}Hi", sgn(q.ci95_hi, 2)); mac(f"RExit{cl}Class", q["class"])
    Lg = pd.read_csv(os.path.join(R, "ledger.csv")) if R else None
    for cls, lab in (("effect detected", "Detected"), ("ruled out at the stated size", "RuledOut"), ("not resolved", "NotResolved")):
        mac(f"nLedger{lab}", int((Lg["class"] == cls).sum()) if Lg is not None else PEND)
    mac("nLedgerClassified", int(Lg["class"].isin(["effect detected", "ruled out at the stated size", "not resolved"]).sum()) if Lg is not None else PEND)
    # the paper's definition of a detected effect needs both criteria; rows without a randomization test are counted apart
    if Lg is not None:
        both = (Lg["class"] == "effect detected") & (pd.to_numeric(Lg.ri_p, errors="coerce") < 0.05)
        ionly = (Lg["class"] == "effect detected") & pd.to_numeric(Lg.ri_p, errors="coerce").isna()
        mac("nLedgerDetectedBoth", int(both.sum())); mac("nLedgerIntervalOnly", int(ionly.sum()))
    else:
        mac("nLedgerDetectedBoth", PEND); mac("nLedgerIntervalOnly", PEND)
    # incumbent exit: counts, randomization p, odds ratio, and the difference between bans and conditional rules
    for c, cl in (("pooled", "Pool"), ("ban", "Ban"), ("conditional", "Cond"), ("ban - conditional", "Diff")):
        q = Sx[(Sx.analysis == "incumbent exit") & (Sx.cell == c)] if Sx is not None else []
        if Sx is None or not len(q):
            for fld in ("Repos", "Incumbents", "RI", "OR"): mac(f"RExit{cl}{fld}", PEND)
            if cl == "Diff":
                for fld in ("Est", "Lo", "Hi", "Class"): mac(f"RExit{cl}{fld}", PEND)
            continue
        q = q.iloc[0]
        mac(f"RExit{cl}Repos", int(q.n_adopters) if pd.notna(q.n_adopters) else "--")
        mac(f"RExit{cl}Incumbents", f"{int(q.incumbents_post):,}".replace(",", "{,}") if pd.notna(q.incumbents_post) else "--")
        mac(f"RExit{cl}RI", f"{q.ri_p:.2f}" if pd.notna(q.ri_p) else "--"); mac(f"RExit{cl}OR", f"{_m.exp(q.est):.1f}")
        if cl == "Diff":
            mac("RExitDiffEst", sgn(q.est, 2)); mac("RExitDiffLo", sgn(q.ci95_lo, 2)); mac("RExitDiffHi", sgn(q.ci95_hi, 2)); mac("RExitDiffClass", q["class"])
    # adoption: peer exposure before and from 2026
    for k, lab in (("peer", "Peer"), ("peer (from 2026)", "PeerLate")):
        q = Sx[(Sx.analysis == "adoption hazard") & (Sx.cell == k)] if Sx is not None else []
        if Sx is None or not len(q):
            for fld in ("Est", "Lo", "Hi"): mac(f"RHaz{lab}{fld}", PEND)
        else:
            q = q.iloc[0]; mac(f"RHaz{lab}Est", sgn(q.est, 2)); mac(f"RHaz{lab}Lo", sgn(q.ci95_lo, 2)); mac(f"RHaz{lab}Hi", sgn(q.ci95_hi, 2))
    # sample before adoption: medians
    if R:
        Bq2 = pd.read_csv(os.path.join(R, "balance.csv"))
        for g, gl in (("adopters", "Adopt"), ("never treated", "Never")):
            q = Bq2[Bq2.group == g].set_index("measure")
            mac(f"Bal{gl}CommitsMed", f"{q.loc['commits', 'median']:.0f}"); mac(f"Bal{gl}ContribMed", f"{q.loc['contributors', 'median']:.0f}")
    else:
        for m_ in ("BalAdoptCommitsMed", "BalNeverCommitsMed", "BalAdoptContribMed", "BalNeverContribMed"): mac(m_, PEND)
    # differences between families in months 0 to 6: range of estimates and of randomization p
    Cn2 = pd.read_csv(os.path.join(R, "contrasts.csv")) if R else None
    if Cn2 is not None:
        q = Cn2[(Cn2.window == "[0,6]") & Cn2.outcome.isin(["commits", "contributors", "newcomers"])]
        mac("ConMin", sgn(q.est.min(), 2)); mac("ConMax", sgn(q.est.max(), 2)); mac("ConRIMin", f"{q.ri_p.min():.2f}"); mac("ConRIMax", f"{q.ri_p.max():.2f}")
        mac("nConResolved", int((q["class"] != "not resolved").sum()))
        ql = Cn2[(Cn2.window == "[7,12]") & (Cn2["class"] == "effect detected") & Cn2.ri_p.isna()]
        mac("nConLongIntervalOnly", NUMW[len(ql)] if len(ql) < len(NUMW) else len(ql))
    else:
        for m_ in ("ConMin", "ConMax", "ConRIMin", "ConRIMax", "nConResolved", "nConLongIntervalOnly"): mac(m_, PEND)
    # family estimates, months 0 to 6: range of the minimum detectable effects
    if E is not None:
        q = E[(E.tag == "main") & (E.method == "dr") & E.cell.isin(["ban", "conditional_mandatory", "conditional_other"]) & (E.window == "[0,6]") & E.outcome.isin(["commits", "contributors", "newcomers"])]
        mac("FamMDEMin", f"{q.mde.min():.2f}"); mac("FamMDEMax", f"{q.mde.max():.2f}")
    else:
        mac("FamMDEMin", PEND); mac("FamMDEMax", PEND)
    # sensitivity rows (Tables E1, E2): point estimates, and ranges for the leave-one-out rows
    RK = {"never-treated comparison only": "NeverOnly", "unconditional estimator": "Uncond", "matched on trajectories": "Matched",
          "onset month": "Onset", "month of the introducing commit": "Commit", "clean core": "Clean", "without mailing-list projects": "NoMail",
          "without rules inherited": "NoOrg", "without adopters whose rule changed content later": "NoChange", "counts relative to the pre-adoption mean": "Prop",
          "from onset to formal adoption": "OnsetGap", "baseline mean3": "BaseMeanThree", "baseline preslump": "BasePreslump", "baseline g-2": "BaseGTwo",
          "baseline g-4": "BaseGFour", "leave one project out": "LooProj", "leave one cohort out": "LooCohort", "earlier sample and event months (85 adopters, 44 controls), unc": "Earlier"}
    Rb2 = pd.read_csv(os.path.join(R, "robustness.csv"), dtype=str).fillna("") if R else None
    for ck, key in RK.items():
        for oc, ol in (("commits", "Commits"), ("contributors", "Contrib"), ("newcomers", "Newc")):
            for w, wl in (("[0,6]", "Short"), ("[7,12]", "Long"), ("[0,1]", "Short")):
                if (key == "OnsetGap") != (w == "[0,1]"): continue
                name = f"Rob{key}{ol}{wl}"
                q = Rb2[Rb2.check.str.startswith(ck) & (Rb2.outcome == oc) & (Rb2.window == w)] if Rb2 is not None else []
                if Rb2 is None or not len(q):
                    if Rb2 is None: mac(name, PEND)
                    continue
                v = q.iloc[0].est
                if "/" in v:
                    a_, b_ = [float(x) for x in v.split("/")]; mac(name, f"{sgn(a_, 2)} to {sgn(b_, 2)}")
                elif v not in ("", "nan"): mac(name, sgn(float(v), 2))
        if Rb2 is not None:
            q = Rb2[Rb2.check.str.startswith(ck)]
            if len(q) and q.iloc[0].n_adopters not in ("", "nan"): mac(f"Rob{key}N", int(float(q.iloc[0].n_adopters)))
    # period of adoption (Table E4)
    for k, kl in (("adopted_before_2026", "Before"), ("adopted_in_2026", "In")):
        for oc, ol in (("commits", "Commits"), ("contributors", "Contrib"), ("newcomers", "Newc")):
            r = cell("period", k, oc, "[0,6]")
            if r is None:
                for fld in ("Est", "PreMean"): mac(f"Per{kl}{ol}{fld}", PEND)
                mac(f"nPer{kl}", PEND); continue
            mac(f"Per{kl}{ol}Est", sgn(r.est, 2)); mac(f"Per{kl}{ol}PreMean", sgn(r.pre_mean, 2))
        r = cell("period", k, "commits", "[0,6]"); mac(f"nPer{kl}", int(r.n_balanced) if r is not None else PEND)
    # pre-adoption path (Figs. 3 and 4): lowest pooled estimate before adoption and pointwise exclusions of zero
    if R:
        Cv = pd.read_csv(os.path.join(R, "curves.csv")); Cv = Cv[(Cv.method == "dr") & Cv.e.between(-12, -2)]
        pp = Cv[(Cv.cell == "pooled") & Cv.outcome.isin(["commits", "contributors", "newcomers"])]
        mac("PreMinPooled", sgn(pp.att.min(), 2))
        ex = lambda q: int(((q.lo95 > 0) | (q.hi95 < 0)).sum())
        mac("nPreExclContrib", NUMW[ex(pp[pp.outcome == "contributors"])])
        fam = Cv[Cv.cell.isin(["ban", "conditional_mandatory", "conditional_other"]) & Cv.outcome.isin(["commits", "contributors", "newcomers"])]
        mac("PreFamMaxExcl", NUMW[max(ex(g) for _, g in fam.groupby(["cell", "outcome"]))])
    else:
        for m_ in ("PreMinPooled", "nPreExclContrib", "PreFamMaxExcl"): mac(m_, PEND)
    # largest shift of the months-0-to-6 estimates under alternative dating and under the sample exclusions
    if Rb2 is not None:
        def shift(checks):
            out = []
            for ck in checks:
                for oc in ("commits", "contributors", "newcomers"):
                    q = Rb2[Rb2.check.str.startswith(ck) & (Rb2.outcome == oc) & (Rb2.window == "[0,6]")]; r0 = cell("main", "pooled", oc, "[0,6]")
                    if len(q) and r0 is not None and "/" not in q.iloc[0].est and q.iloc[0].est not in ("", "nan"): out.append(abs(float(q.iloc[0].est) - r0.est))
            return max(out) if out else float("nan")
        mac("RobDateMaxDiff", f"{shift(['onset month', 'month of the introducing commit']):.2f}")
        mac("RobDropMaxDiff", f"{shift(['without mailing-list projects', 'without rules inherited', 'without adopters whose rule changed content later']):.2f}")
    else:
        mac("RobDateMaxDiff", PEND); mac("RobDropMaxDiff", PEND)
    # bounds (Table E3), accepted commits in months 0 to 6 at M = 0.5
    r = cell("main", "pooled", "commits", "[0,6]")
    mac("BndCommitsHalfLo", sgn(r["rr_M0.5_lo"], 2) if r is not None else PEND); mac("BndCommitsHalfHi", sgn(r["rr_M0.5_hi"], 2) if r is not None else PEND)

    # ------------------------------------------------------------ placebo runs (validity of the inference)
    pm = ("nPlaceboRuns", "PlaceboAdopters", "PlaceboControls", "PlaceboDetectedShort", "PlaceboDetectedLong", "PlaceboDetectedFamilies",
          "PlaceboDetectedContrasts", "PlaceboDetectedExit", "PlaceboExitCIExcl", "PlaceboPretrendReject", "PlaceboMeanEst", "PlaceboMedianMDE")
    dirs = [d for d in sorted(glob.glob(os.path.join(args.placebo_summary, "seed_*"))) if os.path.exists(os.path.join(d, "run_info.json"))]
    if dirs:
        hashes = set(json.load(open(os.path.join(d, "run_info.json")))["code_hash"] for d in dirs)
        if len(hashes) > 1: print("WARNING: placebo runs come from", len(hashes), "versions of the code")
        rd = lambda name: pd.concat([pd.read_csv(os.path.join(d, name)).assign(run=i) for i, d in enumerate(dirs)
                                     if os.path.getsize(os.path.join(d, name)) > 5], ignore_index=True)
        P = rd("estimates.csv"); P = P[(P.method == "dr") & P.outcome.isin([o for o, _ in OUTC]) & P.est.notna()]
        Cp = rd("contrasts.csv"); Cp = Cp[Cp.outcome.isin([o for o, _ in OUTC]) & (Cp.window == "[0,6]") & Cp.est.notna()]
        Sp = rd("secondary.csv"); Sp = Sp[(Sp.analysis == "incumbent exit") & Sp.est.notna() & Sp.cell.isin(["pooled", "ban", "conditional", "ban - conditional"])]
        SJ = [json.load(open(os.path.join(d, "sample.json"))) for d in dirs]
        fam3 = ["ban", "conditional_mandatory", "conditional_other"]
        sets = [("All placebo adopters, months 0 to 6", P[(P.cell == "pooled") & (P.window == "[0,6]")]),
                ("All placebo adopters, months 7 to 12", P[(P.cell == "pooled") & (P.window == "[7,12]")]),
                ("By family, months 0 to 6", P[P.cell.isin(fam3) & (P.window == "[0,6]")]),
                ("By family, months 7 to 12", P[P.cell.isin(fam3) & (P.window == "[7,12]")]),
                ("Family differences, months 0 to 6", Cp),
                ("Incumbent exit, all cells", Sp)]
        pc = lambda v: f"{100 * float(v):.1f}"
        rows = []; stat = {}
        for lab, d in sets:
            if len(d) == 0: rows.append(f"{lab} & 0 & -- & -- & -- & -- & -- \\\\"); stat[lab] = float("nan"); continue
            excl = ((d.ci95_lo > 0) | (d.ci95_hi < 0)).mean(); rip = (d.ri_p < 0.05).mean()
            det = (d["class"] == "effect detected").mean(); ro = (d["class"] == "ruled out at the stated size").mean()
            stat[lab] = det
            rows.append(f"{lab} & {len(d)} & ${d.est.mean():+.3f}$ & {pc(excl)} & {pc(rip)} & {pc(det)} & {pc(ro)} \\\\")
        body("TabPlaceboBody", rows)
        s06 = sets[0][1]
        mac("nPlaceboRuns", len(dirs)); mac("PlaceboAdopters", int(np.median([j["adopters_active"] for j in SJ])))
        _ri = [json.load(open(os.path.join(d, "run_info.json"))) for d in dirs]
        mac("PlaceboB", int(np.median([j["B"] for j in _ri]))); mac("PlaceboR", int(np.median([j["R"] for j in _ri])))
        mac("PlaceboControls", int(np.median([j["never_treated_active"] for j in SJ])))
        for name, lab in (("PlaceboDetectedShort", sets[0][0]), ("PlaceboDetectedLong", sets[1][0]), ("PlaceboDetectedFamilies", sets[2][0]),
                          ("PlaceboDetectedContrasts", sets[4][0]), ("PlaceboDetectedExit", sets[5][0])):
            mac(name, pc(stat[lab]) if stat[lab] == stat[lab] else PEND)
        mac("PlaceboExitCIExcl", pc(((Sp.ci95_lo > 0) | (Sp.ci95_hi < 0)).mean()) if len(Sp) else PEND)
        mac("PlaceboPretrendReject", pc((s06.pretrend_p < 0.05).mean())); mac("PlaceboMeanEst", f"${s06.est.mean():+.3f}$")
        mac("PlaceboMedianMDE", f"{float(s06[s06.outcome == 'commits'].mde.median()):.2f}")
    else:
        for k in pm + ("PlaceboB", "PlaceboR"): mac(k, PEND)
        body("TabPlaceboBody", [f"All placebo adopters, months 0 to 6 & {PEND} & {PEND} & {PEND} & {PEND} & {PEND} & {PEND} \\\\"])
    hdr = ["% Generated by analysis/make_exhibits.py. Do not edit by hand.",
           f"% Codes: {'adjudicated' if J['adjudicated'] else 'first coder (preliminary)'}; results: {'none yet' if not R else info.get('label', '')}"]
    open(args.out, "w").write("\n".join(hdr + L) + "\n")
    print("wrote", args.out, "macros", len(L), "| results:", "pending" if not R else ("PLACEBO" if placebo else "final"))


if __name__ == "__main__":
    main()

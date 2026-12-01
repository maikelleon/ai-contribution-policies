#!/usr/bin/env python3
"""Agreement and adjudication for the family sheet (policy relevance, deontic, disclosure).

  prepare  <second coder's coding_sheet_family.xlsx>
      agreement.json    Krippendorff's alpha (nominal) by dimension: relevance on every row; deontic and disclosure
                        on the rows both coders judged policy-relevant; counts of agreement and disagreement
      adjudication_sheet.xlsx   every row with a disagreement: both codes, the second coder's notes, the passage and the
                        link; the author fills the yellow decision columns. No external codes appear.
  finalize <adjudication_sheet.xlsx with decisions>
      /home/claude/work/rebuild/coding/adjudicated_codes_family.csv   every item: first codes for all dimensions, with
                        relevance, deontic, and disclosure replaced by the adjudicated values for the sheet's rows;
                        clean_core = 1 when both coders agreed on the three dimensions before adjudication
      adjudication_log.csv      one row per disagreement with both codes and the decision
First codes: rebuild/coding/coder1_codes.csv with rebuild/coding/freeze_A4/coder1_codes_freeze.csv over it.
Usage: python3 -I adjudication.py prepare FILE | finalize FILE
"""
import csv, json, os, sys
from collections import Counter
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
HERE = os.path.dirname(os.path.abspath(__file__))
RB = "/home/claude/work/rebuild/coding"
DIMS = ["policy_relevant", "deontic", "disclosure"]
VALID = {"policy_relevant": ["1", "0"], "deontic": ["P0", "P1", "P2", "P3", "offrepo", "closed_intake"],
         "disclosure": ["none", "requested", "required", "attestation", "prohibited_attribution"]}

def norm(dim, v):
    v = "" if v is None else str(v).strip()
    if v.endswith(".0"): v = v[:-2]
    if dim == "deontic": v = v.upper() if v.lower().startswith("p") else v.lower()
    if dim == "disclosure": v = v.lower().replace(" ", "_")
    return v

def first_codes():
    c = {r["id"]: r for r in csv.DictReader(open(f"{RB}/coder1_codes.csv"))}
    for r in csv.DictReader(open(f"{RB}/freeze_A4/coder1_codes_freeze.csv")): c[r["id"]] = r
    return c

def alpha_nominal(pairs):
    """Krippendorff's alpha for two coders, nominal data, no missing values: pairs = [(a, b), ...]."""
    if not pairs: return float("nan")
    o = Counter()
    for a, b in pairs:
        o[(a, b)] += 1; o[(b, a)] += 1
    n_c = Counter()
    for (a, b), k in o.items(): n_c[a] += k
    n = sum(n_c.values())
    if n <= 1: return float("nan")
    do = sum(k for (a, b), k in o.items() if a != b)
    de = sum(n_c[a] * n_c[b] for a in n_c for b in n_c if a != b) / (n - 1)
    return 1.0 if de == 0 else 1 - do / de

def read_sheet(path):
    ws = load_workbook(path, data_only=True)["Coding"]
    hdr = [c.value for c in ws[1]]
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]: continue
        out.append(dict(zip(hdr, row)))
    return out

def prepare(path):
    import shutil
    if os.path.abspath(path) != os.path.abspath(f"{HERE}/second_coder_returned.xlsx"):
        shutil.copy(path, f"{HERE}/second_coder_returned.xlsx")    # the returned sheet, kept with the adjudication
    F = first_codes(); S = read_sheet(path)
    blank = [r["id"] for r in S if norm("policy_relevant", r.get("policy_relevant")) not in ("0", "1")]
    rows, pairs = [], {d: [] for d in DIMS}
    for r in S:
        i = r["id"]; f = F[i]
        a = {d: norm(d, f.get(d)) for d in DIMS}; b = {d: norm(d, r.get(d)) for d in DIMS}
        pairs["policy_relevant"].append((a["policy_relevant"], b["policy_relevant"]))
        if a["policy_relevant"] == "1" and b["policy_relevant"] == "1":
            for d in ("deontic", "disclosure"): pairs[d].append((a[d], b[d]))
        dis = [d for d in DIMS if (d == "policy_relevant" or (a["policy_relevant"] == "1" == b["policy_relevant"])) and a[d] != b[d]]
        rows.append({"id": i, "row": r, "first": a, "second": b, "disagree": dis})
    # family implied by each coding, for repositories whose family-setting artifacts are all in the sheet
    import importlib.util, pandas as pd
    spec = importlib.util.spec_from_file_location("bt", "/home/claude/work/paperA/analysis/build_treatment.py")
    bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)
    Tf = pd.read_csv(f"{HERE}/build_freeze/treatment_A.csv", dtype=str).fillna("")
    If = pd.read_csv(f"{HERE}/build_freeze/items_A.csv", dtype=str).fillna("")
    sec = {x["id"]: x["second"] for x in rows}
    def fam(codes):
        if any(c["policy_relevant"] != "1" for c in codes): return "changed setters"
        deon = "ban" if any(c["deontic"] in ("P0", "P1") for c in codes) else "other"
        mand = any(c["disclosure"] in ("required", "attestation") for c in codes)
        return "ban" if deon == "ban" else ("mandatory" if mand else "other")
    fam_pairs = []
    for _, t in Tf.iterrows():
        ids = [r.id for _, r in If.iterrows() if t.repo in bt.GOVERNS.get(r.repo, [r.repo]) and r.day == t.adoption_day]
        if not ids or any(i not in sec for i in ids): continue
        fam_pairs.append((fam([{d: norm(d, F[i].get(d)) for d in DIMS} for i in ids]), fam([sec[i] for i in ids])))
    agr = {"rows": len(S), "rows_without_relevance_code": blank,
           "family": {"repositories": len(fam_pairs), "agree": sum(a == b for a, b in fam_pairs),
                      "alpha": round(alpha_nominal(fam_pairs), 3)},
           "alpha": {d: round(alpha_nominal(pairs[d]), 3) for d in DIMS},
           "pairs": {d: len(pairs[d]) for d in DIMS},
           "agree": {d: sum(x == y for x, y in pairs[d]) for d in DIMS},
           "rows_with_disagreement": sum(bool(x["disagree"]) for x in rows)}
    json.dump(agr, open(f"{HERE}/agreement.json", "w"), indent=1)
    wb = Workbook(); ws = wb.active; ws.title = "Adjudication"
    hdr = ["id", "repo", "path", "version", "link", "disagreement", "first: relevant", "first: deontic", "first: disclosure",
           "second: relevant", "second: deontic", "second: disclosure", "second coder's notes", "passage",
           "decision: relevant", "decision: deontic", "decision: disclosure", "author's note"]
    F0 = Font(name="Arial", size=10); FB = Font(name="Arial", size=10, bold=True)
    YEL = PatternFill("solid", fgColor="FFF2CC"); GRY = PatternFill("solid", fgColor="E7E6E6")
    for j, h in enumerate(hdr, 1):
        c = ws.cell(row=1, column=j, value=h); c.font = FB; c.fill = YEL if j >= 15 else GRY; c.alignment = Alignment(wrap_text=True)
    k = 1
    for x in rows:
        if not x["disagree"]: continue
        k += 1; r = x["row"]
        vals = [x["id"], r.get("repo"), r.get("path"), r.get("version"), r.get("link"), ", ".join(x["disagree"]),
                x["first"]["policy_relevant"], x["first"]["deontic"], x["first"]["disclosure"],
                x["second"]["policy_relevant"], x["second"]["deontic"], x["second"]["disclosure"], r.get("notes") or "",
                (r.get("passage (start; full passage in the item book or addendum)") or "")[:1500]]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=k, column=j, value=v); c.font = F0; c.alignment = Alignment(wrap_text=(j in (13, 14)), vertical="top")
        for j in range(15, 19):
            c = ws.cell(row=k, column=j); c.fill = YEL; c.font = F0
        # dimensions without disagreement are prefilled with the shared code
        for j, d in zip((15, 16, 17), DIMS):
            if d not in x["disagree"] and x["first"][d] == x["second"][d]: ws.cell(row=k, column=j, value=x["first"][d]).fill = GRY
        ws.row_dimensions[k].height = 90
    for j, w in enumerate([7, 24, 26, 11, 14, 22, 9, 9, 13, 9, 9, 13, 30, 70, 10, 11, 14, 30], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for col, d in zip(("O", "P", "Q"), DIMS):
        dv = DataValidation(type="list", formula1='"' + ",".join(VALID[d]) + '"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"{col}2:{col}{k}")
    ws.freeze_panes = "O2"
    lg = wb.create_sheet("How to decide")
    for i, t in enumerate(["Each row is an item on which the two codings differ. Read the passage (or the link) and enter the code you judge right in the yellow columns; grey cells already hold the code both coders gave.",
                           "Definitions: codebook.pdf, dimensions D1 (relevance), D3 (deontic), D4 (disclosure). If you decide that an item is not policy-relevant, enter 0 and leave deontic and disclosure blank.",
                           "Decide from the text alone. The estimates have not been computed and are not shown here.",
                           f"Agreement before adjudication (Krippendorff's alpha): relevance {agr['alpha']['policy_relevant']}, deontic {agr['alpha']['deontic']}, disclosure {agr['alpha']['disclosure']}."], 1):
        lg.cell(row=i, column=1, value=t).font = F0
    lg.column_dimensions["A"].width = 160
    wb.save(f"{HERE}/adjudication_sheet.xlsx")
    print(json.dumps(agr, indent=1))

def finalize(path):
    F = first_codes()
    ws = load_workbook(path, data_only=True)["Adjudication"]
    hdr = [c.value for c in ws[1]]
    dec, log, missing = {}, [], []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]: continue
        r = dict(zip(hdr, row)); i = r["id"]
        d = {dm: norm(dm, r[f"decision: {lab}"]) for dm, lab in zip(DIMS, ("relevant", "deontic", "disclosure"))}
        if d["policy_relevant"] not in ("0", "1") or (d["policy_relevant"] == "1" and (d["deontic"] not in VALID["deontic"] or d["disclosure"] not in VALID["disclosure"])):
            missing.append(i); continue
        dec[i] = d
        log.append({"id": i, "disagreement": r["disagreement"],
                    **{f"first_{dm}": norm(dm, r[f"first: {lab}"]) for dm, lab in zip(DIMS, ("relevant", "deontic", "disclosure"))},
                    **{f"second_{dm}": norm(dm, r[f"second: {lab}"]) for dm, lab in zip(DIMS, ("relevant", "deontic", "disclosure"))},
                    **{f"decision_{dm}": d[dm] for dm in DIMS}, "note": r.get("author's note") or ""})
    if missing: sys.exit(f"Decisions missing or invalid for: {missing}")
    second = {r["id"]: r for r in read_sheet(f"{HERE}/second_coder_returned.xlsx")} if os.path.exists(f"{HERE}/second_coder_returned.xlsx") else {}
    out = []
    cols = list(next(iter(F.values())).keys())
    for i, f in F.items():
        r = dict(f)
        if i in second:
            a = {d: norm(d, f.get(d)) for d in DIMS}; b = {d: norm(d, second[i].get(d)) for d in DIMS}
            agree = a["policy_relevant"] == b["policy_relevant"] and (a["policy_relevant"] == "0" or (a["deontic"] == b["deontic"] and a["disclosure"] == b["disclosure"]))
            r["clean_core"] = "1" if agree else "0"
            if i in dec:
                for d in DIMS: r[d] = dec[i][d]
                if dec[i]["policy_relevant"] == "0":
                    for d in ("role", "deontic", "disclosure"): r[d] = "" if d != "role" else r[d]
        else:
            r["clean_core"] = ""
        out.append(r)
    dst = f"{RB}/adjudicated_codes_family.csv"
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols + ["clean_core"]); w.writeheader(); w.writerows(out)
    with open(f"{HERE}/adjudication_log.csv", "w", newline="") as fh:
        if log:
            w = csv.DictWriter(fh, fieldnames=list(log[0].keys())); w.writeheader(); w.writerows(log)
    print("adjudicated codes:", dst, "items", len(out), "decisions", len(log))

if __name__ == "__main__":
    {"prepare": prepare, "finalize": finalize}[sys.argv[1]](sys.argv[2])

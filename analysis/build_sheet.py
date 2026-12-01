#!/usr/bin/env python3
"""Second coder's smaller sheet for the December 4 submission (family-defining dimensions only).

Part A: the items that set each repository's family on its adoption day (build/items_A.csv merged with
build/treatment_A.csv), with agent-instruction files shown at their adoption-day version (addendum), plus the
registry refresh candidates and the three comparison projects with a policy (new items R01 to R13).
Columns to code: policy_relevant, deontic, disclosure, notes. No first-coder codes and no external codes appear.
Output: freeze/second_coder_dec2/ and freeze/second_coder_family_sheet.zip
Usage: python3 -I build_sheet.py
"""
import json, os, re, shutil, subprocess, sys, zipfile
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
HERE = os.path.dirname(os.path.abspath(__file__)); PA = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import passagelib as pl
OUT = f"{HERE}/second_coder_dec2"
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(f"{OUT}/fulltext", exist_ok=True)
CL = f"{HERE}/clones"

def git_show(repo, sha, path):
    p = subprocess.run(["git", "show", f"{sha}:{path}"], cwd=f"{CL}/{repo.replace('/', '__')}", capture_output=True, text=True, errors="replace")
    return p.stdout if p.returncode == 0 else None

def meta(repo, sha):
    p = subprocess.run(["git", "show", "-s", "--format=%H%x01%cI", sha], cwd=f"{CL}/{repo.replace('/', '__')}", capture_output=True, text=True)
    h, cd = p.stdout.strip().split("\x01")
    return h, pd.Timestamp(cd).tz_convert("UTC").strftime("%Y-%m-%d")

def clean(s):
    s = "".join(ch if (ord(ch) < 0x10000 and (ch.isprintable() or ch in "\n\t")) else "" for ch in s)
    return s.replace("\t", "    ")

# ------------------------------------------------------------------ items that set families
# Treatment table of the freeze build (new items, first codes, dates and commits of first rule-stating versions).
# Family-setting items: items dated on their repository's adoption day, rules of governance repositories included.
# Earlier setters that an R item displaced stay in the sheet, since adjudication of the R item may restore them.
import importlib.util
spec = importlib.util.spec_from_file_location("bt", f"{PA}/analysis/build_treatment.py"); bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)
T = pd.read_csv(f"{HERE}/build_freeze/treatment_A.csv", dtype=str).fillna("")
I = pd.read_csv(f"{HERE}/build_freeze/items_A.csv", dtype=str).fillna("")
lst = [{**r.to_dict(), "target": t} for _, r in I.iterrows() for t in bt.GOVERNS.get(r.repo, [r.repo])]
X = pd.DataFrame(lst).merge(T[["repo", "adoption_day"]].rename(columns={"repo": "target"}), on="target").query("day == adoption_day")
keep = set(X.id) | {i for i in json.load(open(f"{HERE}/sheet_v1_ids.json")) if i != "A212"}
S = I[I.id.isin(keep) & ~I.id.str.startswith("R")].sort_values(["repo", "id"])
packet = {json.loads(l)["id"]: json.loads(l) for l in open("/home/claude/work/rebuild/coding/packet/items_v1_frozen.jsonl")}

def full_sha(repo, ref):
    p = subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd=f"{CL}/{repo.replace('/', '__')}", capture_output=True, text=True)
    return p.stdout.strip()

rows, addendum = [], []
for _, r in S.iterrows():
    it = packet[r.id]
    if r.artifact == "agent-instruction file":
        sha = full_sha(r.repo, r.commit)      # the commit of the version dated on the adoption day (corrected at the freeze)
        text = git_show(r.repo, sha, r.path) if sha else None
        assert text is not None, (r.id, r.repo, r.commit)
        open(f"{OUT}/fulltext/{r.id}_v{r.day}.txt", "w").write(text)
        psg = pl.agent_passage(text)   # agent files: blocks that mention AI or carry a contribution directive
        url = f"https://github.com/{r.repo}/blob/{sha}/{r.path}"
        addendum.append({"id": r.id, "repo": r.repo, "path": r.path, "day": r.day, "url": url, "passage": psg,
                         "what": "agent-instruction file at the version of its adoption day"})
        rows.append({"id": r.id, "repo": r.repo, "path": r.path, "version": r.day, "read_in": "addendum", "url": url, "passage": psg})
    else:
        rows.append({"id": r.id, "repo": r.repo, "path": r.path, "version": r.day, "read_in": "item book", "url": it["url"],
                     "passage": it.get("passage") or ""})

# ------------------------------------------------------------------ new items (refresh candidates and comparison projects)
NEW = [  # id, repo whose rule it is, repository holding the file, commit, files, what it is
    ("R01", "curl/curl", "curl/curl", "a9aafbea", ["docs/CONTRIBUTE.md"], "earlier rule than the registry's first curl artifact"),
    ("R02", "ghostty-org/ghostty", "ghostty-org/ghostty", "e71c23802f", ["CONTRIBUTING.md"], "merged pull request #8289"),
    ("R03", "llvm/llvm-project", "llvm/llvm-project", "829ea59dda", ["llvm/docs/DeveloperPolicy.rst", "llvm/docs/FAQ.rst"], "merged pull request #91014"),
    ("R04", "open-telemetry/opentelemetry-collector", "open-telemetry/community", "b4abf250fb", ["guides/contributor/genai.md", "guides/README.md"], "merged pull request #2417 in the governing repository"),
    ("R05", "prettier/prettier", "prettier/prettier", "26321b02f8", ["CONTRIBUTING.md"], "merged pull request #18543"),
    ("R06", "pypa/pip", "pypa/pip", "2887964609", ["docs/html/development/contributing.rst"], "merged pull request #13470"),
    ("R07", "python/cpython", "python/devguide", "1ffa42a43a", ["getting-started/generative-ai.rst"], "merged pull request #1451 in the governing repository"),
    ("R08", "pyvista/pyvista", "pyvista/pyvista", "fa3b6b0b7a", ["CONTRIBUTING.rst"], "merged pull request #8319"),
    ("R09", "scikit-learn/scikit-learn", "scikit-learn/scikit-learn", "36104b5788", ["doc/developers/contributing.rst"], "earlier Automated Contributions Policy (#29287)"),
    ("R10", "servo/servo", "servo/servo", "9ff900e166", ["CONTRIBUTING.md"], "merged pull request #32287"),
    ("R11", "simdjson/simdjson", "simdjson/simdjson", "5891d4b64b", ["AI_USAGE_POLICY.md"], "comparison project with a policy"),
    ("R12", "php/php-src", "php/php-src", "04ae8d952c", ["CONTRIBUTING.md"], "comparison project with a policy"),
    ("R13", "antiwork/gumroad", "antiwork/gumroad", "80da0b3c26", ["CONTRIBUTING.md"], "comparison project flagged by an automated scan"),
]
new_meta = []
for nid, repo, holder, sha, files, what in NEW:
    full, day = meta(holder, sha)
    parts, ftexts = [], []
    for f in files:
        t = git_show(holder, full, f)
        assert t is not None, (nid, f)
        open(f"{OUT}/fulltext/{nid}__{f.replace('/', '__')}.txt", "w").write(t)
        p = pl.passage(t)
        if p.strip(): parts.append(f"=== {f} ===\n{p}")
    psg = "\n\n".join(parts)
    url = f"https://github.com/{holder}/blob/{full}/{files[0]}"
    addendum.append({"id": nid, "repo": repo, "path": "; ".join(files) + (f" (in {holder})" if holder != repo else ""), "day": day,
                     "url": url, "passage": psg, "what": what})
    rows.append({"id": nid, "repo": repo, "path": "; ".join(files), "version": day, "read_in": "addendum", "url": url, "passage": psg})
    new_meta.append({"id": nid, "repo": repo, "holder": holder, "commit": full, "day": day, "files": files, "what": what})
json.dump(new_meta, open(f"{HERE}/new_items.json", "w"), indent=1)

# ------------------------------------------------------------------ addendum PDF (same layout as the item book)
def esc(s):
    return (s.replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%").replace("$", r"\$").replace("#", r"\#")
             .replace("_", r"\_").replace("{", r"\{").replace("}", r"\}").replace("~", r"\textasciitilde{}").replace("^", r"\textasciicircum{}"))
tex = [r"""\documentclass[10pt]{article}
\usepackage[margin=0.9in]{geometry}
\usepackage{fontspec}\setmainfont{Liberation Serif}\setmonofont[Scale=0.85]{DejaVu Sans Mono}
\usepackage{fvextra}\usepackage{xcolor}\usepackage[colorlinks=true,urlcolor=blue,linkcolor=blue]{hyperref}
\usepackage{titlesec}\titleformat{\section}{\normalfont\large\bfseries}{}{0pt}{}\setcounter{secnumdepth}{0}
\setlength{\parindent}{0pt}\setlength{\parskip}{4pt}
\begin{document}
{\LARGE Item book addendum}\par\medskip
{\large AI-contribution rules, family sheet of December 2, 2026}\par\medskip
Agent-instruction files are shown at the version that was current on the adoption day, with every block that mentions AI or
gives a contribution directive (pull requests, issues, commits, attribution); for these, code this text and not the passage in the
original item book. Items R01 to R13 are new. Each entry gives the repository, the file, the date on which
the version reached the default branch, the link to the file at that commit, and the passage.
Full texts are in the folder \texttt{fulltext}.\par
\tableofcontents\newpage
"""]
for a in addendum:
    tex.append(f"\\section{{{a['id']} {esc(a['repo'])}}}")
    tex.append(f"\\texttt{{{esc(a['path'])}}}\\\\ Version of {a['day']} $\\cdot$ {esc(a['what'])}\\\\ \\url{{{a['url']}}}\\par")
    body = clean(a["passage"]) or "(No block mentioning AI. Read the full text.)"
    tex.append("\\begin{Verbatim}[breaklines=true,breakanywhere=true,fontsize=\\small,frame=leftline]\n" + body.replace("\\end{Verbatim}", "end Verbatim") + "\n\\end{Verbatim}")
tex.append(r"\end{document}")
os.makedirs(f"{HERE}/build_addendum", exist_ok=True)
open(f"{HERE}/build_addendum/item_book_addendum.tex", "w").write("\n".join(tex))
for _ in range(2):
    subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "item_book_addendum.tex"], cwd=f"{HERE}/build_addendum", capture_output=True, timeout=900)
shutil.copy(f"{HERE}/build_addendum/item_book_addendum.pdf", f"{OUT}/item_book_addendum.pdf")
shutil.copy("/home/claude/work/rebuild/coding/second_coder/packet/codebook.pdf", f"{OUT}/codebook.pdf")

# ------------------------------------------------------------------ coding sheet
wb = Workbook()
F = Font(name="Arial", size=10); FB = Font(name="Arial", size=10, bold=True); FT = Font(name="Arial", size=14, bold=True)
YEL = PatternFill("solid", fgColor="FFF2CC"); GRY = PatternFill("solid", fgColor="E7E6E6"); thin = Side(style="thin", color="BFBFBF")
lg = wb.active; lg.title = "Legend"
lg["A1"] = "Family sheet: AI-contribution rules (second coder), due Wednesday, December 2, 2026, 12:00 noon Eastern"; lg["A1"].font = FT
lines = [
    "Code every row of the sheet Coding, in three yellow columns only: policy_relevant, deontic, disclosure (notes is optional). Grey columns are fixed.",
    "The definitions are those of D1, D3, and D4 in codebook.pdf, unchanged. The other dimensions of the full sheet are not needed for this deadline.",
    "Where to read each item is in the column read_in: 'item book' means item_book.pdf of the packet you already have (same ID); 'addendum' means item_book_addendum.pdf in this folder.",
    "Agent-instruction files are coded at the version of their adoption day, shown in the addendum, even where you have already coded the original item-book passage.",
    "If you already coded a row marked 'item book' in the full sheet, copy your three codes here. Items R01 to R13 are new.",
    "For items that are not policy-relevant, enter 0 in policy_relevant and leave deontic and disclosure blank.",
    "Work alone, as before: no first codes, no other studies' codes, no outcome data. Return this file by Wednesday noon; the full sheet stays due December 15.",
]
for i, t in enumerate(lines, 3):
    lg[f"A{i}"] = t; lg[f"A{i}"].font = F; lg[f"A{i}"].alignment = Alignment(wrap_text=True, vertical="top")
n = len(rows) + 1
r = 3 + len(lines) + 1
lg[f"A{r}"] = "Progress"; lg[f"A{r}"].font = FB
lg[f"A{r+1}"] = "Rows in the sheet"; lg[f"B{r+1}"] = f"=COUNTA(Coding!A2:A{n})"
lg[f"A{r+2}"] = "Rows with policy_relevant coded"; lg[f"B{r+2}"] = f"=COUNTA(Coding!H2:H{n})"
lg[f"A{r+3}"] = "Share coded"; lg[f"B{r+3}"] = f"=IF(B{r+1}=0,0,B{r+2}/B{r+1})"; lg[f"B{r+3}"].number_format = "0.0%"
for k in range(1, 4):
    lg[f"A{r+k}"].font = F; lg[f"B{r+k}"].font = F
r += 5
lg[f"A{r}"] = "Columns to code and allowed values"; lg[f"A{r}"].font = FB
vals = [("policy_relevant", "1, 0"), ("deontic", "P0, P1, P2, P3, offrepo, closed_intake"),
        ("disclosure", "none, requested, required, attestation, prohibited_attribution"), ("notes", "free text (quote the words that decided a close call)")]
for i, (c, v) in enumerate(vals, r + 1):
    lg[f"A{i}"] = c; lg[f"B{i}"] = v; lg[f"A{i}"].font = F; lg[f"B{i}"].font = F
lg.column_dimensions["A"].width = 40; lg.column_dimensions["B"].width = 100
cs = wb.create_sheet("Coding")
hdr = ["id", "repo", "path", "version", "read_in", "link", "passage (start; full passage in the item book or addendum)",
       "policy_relevant", "deontic", "disclosure", "notes"]
for j, h in enumerate(hdr, 1):
    c = cs.cell(row=1, column=j, value=h); c.font = FB; c.fill = YEL if j >= 8 else GRY
    c.alignment = Alignment(wrap_text=True, vertical="center"); c.border = Border(bottom=thin)
for i, x in enumerate(rows, 2):
    v = [x["id"], x["repo"], x["path"], x["version"], x["read_in"], x["url"], clean(x["passage"][:700])]
    for j, val in enumerate(v, 1):
        c = cs.cell(row=i, column=j, value=val); c.font = F; c.alignment = Alignment(wrap_text=(j == 7), vertical="top")
        if isinstance(val, str): c.data_type = "s"   # text, never a formula (passages can begin with "="; fixed December 1)
    cs.cell(row=i, column=6).hyperlink = x["url"]; cs.cell(row=i, column=6).font = Font(name="Arial", size=10, color="0563C1", underline="single")
    for j in range(8, 12):
        c = cs.cell(row=i, column=j); c.fill = YEL; c.font = F; c.alignment = Alignment(vertical="top", wrap_text=(j == 11))
    cs.row_dimensions[i].height = 60
for j, w in enumerate([7, 26, 30, 11, 10, 14, 60, 10, 12, 16, 40], 1):
    cs.column_dimensions[get_column_letter(j)].width = w
cs.freeze_panes = "H2"
def dv(col, values):
    d = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True, showErrorMessage=True,
                       errorTitle="Allowed values", error="Pick a value from the list (see the Legend sheet).")
    cs.add_data_validation(d); d.add(f"{col}2:{col}{n}")
dv("H", ["1", "0"]); dv("I", ["P0", "P1", "P2", "P3", "offrepo", "closed_intake"])
dv("J", ["none", "requested", "required", "attestation", "prohibited_attribution"])
wb.save(f"{OUT}/coding_sheet_family.xlsx")
open(f"{OUT}/README.txt", "w").write(
    "Family sheet for the AI-contribution rules study (December 2, 2026)\n\n"
    "coding_sheet_family.xlsx  one row per item; fill policy_relevant, deontic, disclosure (sheet Coding); see the Legend sheet\n"
    "item_book_addendum.pdf    agent-instruction files at their adoption-day version, and the new items R01 to R13\n"
    "codebook.pdf              the same codebook as in your packet (dimensions D1, D3, D4)\n"
    "fulltext/                 full texts of the addendum items\n\n"
    f"Rows: {len(rows)} ({sum(x['read_in'] == 'item book' for x in rows)} read in the original item book, "
    f"{sum(x['read_in'] == 'addendum' for x in rows)} in the addendum).\n"
    "Due: Wednesday, December 2, 2026, 12:00 noon Eastern. The full sheet stays due December 15.\n")
zp = f"{HERE}/second_coder_family_sheet.zip"
if os.path.exists(zp): os.remove(zp)
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, fs in os.walk(OUT):
        for f in sorted(fs):
            z.write(os.path.join(root, f), os.path.join("family_sheet_2026-12-02", os.path.relpath(os.path.join(root, f), OUT)))
print("rows", len(rows), "addendum", len(addendum), "pdf", os.path.getsize(f"{OUT}/item_book_addendum.pdf"), "zip", os.path.getsize(zp))

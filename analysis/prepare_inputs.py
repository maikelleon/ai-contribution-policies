#!/usr/bin/env python3
"""Lay out the series of this repository as the analysis code reads them.

run_accepted_work.py reads its inputs from the folder named by the environment variable ACCEPTED_WORK_DATA:
out/panel_repo_month.csv.gz, out/author_month/<owner>__<name>.csv.gz (columns author_key, month, commits),
out/repo_intake_stats.csv, api_order.txt, and coding/original_units.csv. This script builds that folder from series/
and registry/. Accounts of AI coding agents keep their salted hash with the marker the code recognizes (gh:...-agent),
so the check that removes them from the counts of people runs as in the article.
Usage: python3 analysis/prepare_inputs.py [WORK_DIR]   (default: work/ at the top of the repository)
"""
import os, shutil, sys
import pandas as pd

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(TOP, "work")
for d in ("out/author_month", "coding"):
    os.makedirs(os.path.join(W, d), exist_ok=True)
shutil.copy(os.path.join(TOP, "series", "accepted_work_panel.csv.gz"), os.path.join(W, "out", "panel_repo_month.csv.gz"))
shutil.copy(os.path.join(TOP, "series", "repository_groups.tsv"), os.path.join(W, "api_order.txt"))
shutil.copy(os.path.join(TOP, "series", "repository_automation_share.csv"), os.path.join(W, "out", "repo_intake_stats.csv"))
shutil.copy(os.path.join(TOP, "registry", "exploratory_units.csv"), os.path.join(W, "coding", "original_units.csv"))
A = pd.read_csv(os.path.join(TOP, "series", "author_months.csv.gz"), dtype={"author": str})
A["author_key"] = A.author.where(A.agent_account == 0, "gh:" + A.author + "-agent")
for repo, g in A.groupby("repo"):
    g[["repo", "author_key", "month", "commits"]].to_csv(
        os.path.join(W, "out", "author_month", repo.replace("/", "__") + ".csv.gz"), index=False, compression="gzip")
print("inputs in", W, "| repositories with author months:", A.repo.nunique())
print("next: ACCEPTED_WORK_DATA=" + W + " python3 analysis/run_accepted_work.py --treatment registry/repositories.csv ...")

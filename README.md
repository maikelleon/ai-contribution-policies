# AI-Contribution Policies in Open Source: Accepted Work and the Contributor Base After Adoption

Replication package for the article of this title by Maikel Leon, Department of Business Technology, University of Miami Business School, Coral Gables, Florida, United States (mleon@miami.edu).

The repository holds the registry of rules, the codes, the monthly series, the analysis code, and the output of every estimate. The analysis code that produced the estimates is identified by the SHA-256 hash `5999564a48566031be9eca8a828ea77716cf241bf2e28c6b7202199e63ae6486`, recorded in `analysis/CODE_HASH.txt` and checked by `run_accepted_work.py --confirm`.

## Contents

- `registry/`: candidate artifacts (`candidate_artifacts.csv`); rule-stating artifacts with the introducing commit, the commit day, the day the rule reached the default branch, and the basis of that date (`rule_artifacts.csv`); repositories with adoption day, family, content of the first rule, and onset (`repositories.csv`, the treatment table of the analysis, built from the adjudicated codes), and the same table built from the first coding, on which the placebo runs were made before the adjudicated codes existed (`repositories_first_coding.csv`); the date corrections of the audit and of the final scan, the landing audit (and its check for the artifacts added or extracted at the final scan), the onset dates, and the screened titles of the onset search; the units of the exploratory analysis, kept for the sensitivity row (`exploratory_units.csv`); and the full text of 186 rule-stating artifacts at the version dated in the registry (`texts/`).
- `coding/`: the codebook; the first coding of every artifact; the second coding of relevance, stance, and disclosure for the artifacts that set or could set a family; agreement (Krippendorff's alpha); the adjudication log; the adjudicated codes; and the comparison with the public codes of Hora, Robbes, and Zacchiroli (2026), on the adjudicated codes (reported in the article) and on the first coding.
- `sources/`: candidate lists (community lists of AI policies; press, surveys, and project announcements; popular repositories in eleven programming languages) and the search terms.
- `series/`: the monthly accepted-work panel with the columns the study uses (`accepted_work_panel.csv.gz`); author-month commits with every identity replaced by a salted hash whose salt is withheld, with a flag for the accounts of AI coding agents identified from the identity strings before hashing (`author_months.csv.gz`); the sample group of each repository (`repository_groups.tsv`); and the share of commits made by the most active automation account (`repository_automation_share.csv`). No pull-request measure is included.
- `analysis/`: the analysis code (`run_accepted_work.py`, `build_treatment.py`, `didlib.py`, `authorlib.py`), the exhibit generator, the scripts that built the data and the second coder's sheet, the layout script (`prepare_inputs.py`), the record of the analysis-plan amendment that the estimation run requires (`release.json`), and the hash.
- `results/`: sample counts (`flow/`), the 100 placebo runs on repositories without a rule (`placebo/`), and the estimation run (`confirmatory/`, with the evidence ledger). In `ledger.csv`, rows without a randomization p-value (an empty `ri_p`, as for the differences between families in months 7 to 12) are labeled by the bootstrap interval alone; the article's definition of a detected effect requires both the interval and the randomization test, so the article does not count those rows as detected.
- `empirical_standards_checklist.md`: each essential attribute of the general and repository-mining standards of the Empirical Standards for Software Engineering Research, and of the supplements they invoke, with the place where the article addresses it.

## Reproduction

The code needs Python 3 with numpy, pandas, and scipy (openpyxl for the coding scripts). From the top of the repository:

```
python3 analysis/prepare_inputs.py
export ACCEPTED_WORK_DATA=work
python3 analysis/run_accepted_work.py --flow-only --treatment registry/repositories.csv
python3 analysis/run_accepted_work.py --dry-run --light --seed-placebo 64 --B 199 --R 199 --treatment registry/repositories_first_coding.csv
python3 analysis/run_accepted_work.py --confirm 5999564a48566031be9eca8a828ea77716cf241bf2e28c6b7202199e63ae6486 --extracted 2026-11-10 --treatment registry/repositories.csv
```

The first command lays out the series in `work/` as the scripts read them. The next three reproduce the sample counts, placebo run 64 (any seed k from 1 to 100 reproduces placebo run k; the placebo runs use the treatment table of the first coding, as they were made before adjudication), and every estimate of the article; outputs are written to `out/`. The estimation run takes about an hour on two cores.

## License

- Code (`analysis/`): MIT License, see `LICENSE`.
- Data and documentation (`registry/`, `coding/`, `sources/`, `series/`, `results/`, and the checklist): Creative Commons Attribution 4.0 International (CC BY 4.0), see `LICENSE-DATA.md`, with two exceptions. The policy texts in `registry/texts/` are quoted from public repositories and remain under the licenses of their projects. The comparison files in `coding/` reproduce, for the 39 paired policies, codes published by Hora, Robbes, and Zacchiroli (2026; doi:10.5281/zenodo.22212208) under CC BY 4.0, with attribution to those authors.

## Citation

Please cite the article: Maikel Leon, "AI-Contribution Policies in Open Source: Accepted Work and the Contributor Base After Adoption."

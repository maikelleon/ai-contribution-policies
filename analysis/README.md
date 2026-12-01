# Analysis code of the accepted-work study

build_treatment.py     registry items + codes + landing days -> build/treatment_A.csv (one row per repository), build/items_A.csv
run_accepted_work.py   estimation. Reads only the accepted-work columns of the repository-month series (commits, authors,
                       newcomers, reverted90, core_authors) and the per-author monthly commit counts.
                       --flow-only        sample counts on the dates of the registry; nothing is estimated
                       --dry-run          placebo run on repositories without a rule (add --light for the main cells only)
                       --confirm <hash>   estimates; needs release.json and adjudicated codes
didlib.py              staggered difference-in-differences: group-time effects, doubly robust estimator, inference
authorlib.py           peer exposure, incumbent exit, adoption model
make_exhibits.py       writes paper/generated.tex (numbers, table bodies, figure series) from build/ and an output folder
prepare_inputs.py      lays out series/ and registry/ in the folder the scripts read (ACCEPTED_WORK_DATA)
placebo_battery.sh     placebo runs: placebo_battery.sh FIRST LAST B R
The code hash covers run_accepted_work.py, build_treatment.py, didlib.py, and authorlib.py.

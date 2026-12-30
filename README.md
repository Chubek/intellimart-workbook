# Intellimart Workbook · 01
## From a carton of milk to a generated extension

Start with [the workbook](Workbook.md). Keep [the field notes](Field-notes.md) open alongside it. Each chapter asks for a concrete design artifact or experiment. Compare your results with [the review guide](Review.md) after each pass.

The running case follows lot A17 through one branch, two tills, a network outage and a recall. All prices, policies, devices and observations are fictional. The proposed interfaces and MartSpec syntax are design material. The executable lab is a small Python and SQLite reference model independent of libstone.

From this directory, with Python 3.9+ including sqlite3, run

    python3 lab/ledger.py
    python3 -m unittest discover -s lab -v

No network, package install or physical devices are required. Each run uses a fresh in-memory database. To explore your own sequence, copy lab/day.csv and pass the copy's path to ledger.py. The optional Makefile provides make demo and make check.

Suggested passes

1. Chapters 1–4 establish the retail rules and SDK. Run the lab before porting anything.
2. Chapters 5–8 distribute the store across terminals and devices.
3. Chapters 9–12 generate and qualify a plugin, then run opening day.
4. Use the review guide to record remaining risks. A passing model test only establishes behavior inside that model.

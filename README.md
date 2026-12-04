# IoT Temperature Readings — Time-Series EDA

Time-series exploratory analysis of 97,606 temperature readings from two IoT
sensors — one inside a room, one outside it — recorded over 28 July – 8 December
2018. The analysis cleans the data, plots the indoor/outdoor series, aggregates
by month, finds the hottest and coldest days, and classifies every reading into
a heat-index zone.

The headline finding is not in the data — it is in the dates. The original
2020 run of this analysis parsed the timestamps month-first wherever the day
was ≤ 12, scrambling the month of 45% of the rows and reporting hottest and
coldest months (February, May, June) that have no data at all. This repo
reproduces the original analysis, diagnoses that bug, and reports the corrected
numbers alongside the original ones. Details in
[`results/original_2020_outputs.md`](results/original_2020_outputs.md).

## Results

| | Original (2020) | Corrected (this repo) |
|---|---|---|
| Recording period | 11 Jan – 10 Dec 2018 | **28 Jul – 8 Dec 2018** (86 distinct dates) |
| Hottest month | February, May, October | **October** — overall mean 39.3 °C; outdoor median highest in **November** (40 °C) |
| Coldest month | June | **August** — overall mean 30.5 °C; outdoor median lowest in **September** (29 °C) |
| Hottest reading | 51 °C (September) | 51 °C, outdoors, **30 Sep 2018** — same value, now on its real date |
| Coldest reading | 21 °C (March) | 21 °C, indoors, **3 Dec 2018** |
| Most common heat zone | Yellow, 43,542 (44.6%) | **Yellow, 43,542 (44.61%) — unchanged** |
| Heat zones | Yellow 44.6% / Green 42.7% / Orange 12.7% | **Yellow 44.61% / Green 42.68% / Orange 12.71% / Red 0%** |

What the data actually says:

- **Indoor is buffered, outdoor is not.** Indoor readings sit in a tight band
  (21–41 °C, median ~30–32 °C every month) while outdoor readings swing
  24–51 °C.
- **A step-change in mid-September.** Outdoor medians hold at 29–32 °C from
  July through mid-September, then jump to ~42–48 °C from around 17 September
  and stay there through December. It is a step, not a slope, so it reads as a
  sensor relocation / recalibration / change in what "outside" meant rather
  than weather. September's monthly median (29 °C) hides the break — 38,074 of
  September's 42,740 rows fall before 17 September.
- **Uneven coverage.** September (42,740 rows) and October (36,252) dominate;
  July has only 154 readings over 4 days. There are two long gaps with no
  readings at all: 1–8 October and 6–16 November.
- **Heat zones:** 57% of readings sit above the 32 °C Green band; nothing ever
  reaches Red (≥ 54 °C). The maximum is 51 °C (two readings, 30 September),
  at the top of a smooth tail — 51 readings at 50 °C, 247 at 49 °C — so it is
  not a lone outlier.

Monthly medians (°C):

| Month | Indoor | Outdoor |
|---|---:|---:|
| July | 31 | 32 |
| August | 30 | 31 |
| September | 31 | 29 |
| October | 32 | 39 |
| November | 30 | 40 |
| December | 29 | 37 |

![Monthly median temperature, indoor vs outdoor](plots/monthly_median_line.png)

![Heat-index zone distribution](plots/heat_zones.png)

## The date bug, in full

The raw timestamps are day-first strings like `28-07-2018 07:06`. Three facts
establish that:

1. The strings `28-07-2018` and `31-10-2018` occur in the file — neither can
   be month-first.
2. The dataset's own description gives the recording period as "28-07-2018 to
   08-12-2018", i.e. 28 July to 8 December 2018.
3. The dataset is Indian (recorded with a device provided by LimelightIT
   Research; the heat-index table is India's), where DD-MM-YYYY is standard.

The original notebook called `pd.to_datetime` with no format. In 2020 that
silently parsed each string the way dateutil guessed — month-first when the
day was ≤ 12, day-first otherwise. Re-running that parse on the bundled file
reproduces the notebook's saved monthly table **exactly** (every mean/std/min/
max to 6 decimal places), confirming the bundled file is the same data and
that this is what the original run did. Under the correct day-first parse,
**44,310 of 97,606 rows (45.4%) change date**. On modern pandas the original
call does not even run — pandas 3 refuses to guess an ambiguous format and
raises `ValueError` — so the explicit `format='%d-%m-%Y %H:%M'` in
`src/analysis.py` is required, not cosmetic.

Two smaller original bugs were also fixed, and are documented in the notebook:

- **Hottest/coldest day:** the original reported `groupby.max()['Day']` — the
  largest day-*number* in the month — paired with the month's max temperature,
  whether or not that temperature fell on that day (e.g. "January, day 12,
  48 °C" when the 48 °C reading was on the 11th). The corrected table reports
  the actual date of each extreme reading.
- **Monthly box plot labels:** the original set x-ticks at 1..12 while seaborn
  places the boxes at 0..11, shifting every month label by one. Fixed by
  labelling the boxes that actually exist.

## Repo layout

```
iot-temperature-eda/
├── iot_temperature_eda.ipynb   # cleaned notebook, executed — all outputs are real
├── src/
│   └── analysis.py             # load / clean / aggregate / plot (the notebook calls this)
├── data/
│   ├── IOT-temp.csv            # 97,606 readings (Kaggle upstream; LGPL-3.0)
│   └── README.md               # provenance + identity verification
├── scripts/
│   ├── download_data.py        # re-downloads the CSV from Kaggle, checks its md5
│   └── build_notebook.py       # rebuilds + executes the notebook from scratch
├── plots/                      # the 8 figures, regenerated by the re-run
├── results/
│   └── original_2020_outputs.md  # the original notebook's saved outputs, verbatim
├── requirements.txt
├── LICENSE                     # MIT (code); dataset itself is LGPL-3.0, see data/README.md
└── .gitignore
```

## Reproduce

```bash
pip install -r requirements.txt
python -m src.analysis            # prints the tables, writes plots/
python scripts/download_data.py   # re-downloads data/IOT-temp.csv from Kaggle, verifies md5
python scripts/build_notebook.py  # rebuilds + executes iot_temperature_eda.ipynb
```

Requires Python 3.12, numpy, pandas, matplotlib, seaborn. Re-running
`python -m src.analysis` reproduces every number in this README.

## Data

`data/IOT-temp.csv` — 97,606 rows, 5 columns (`id`, `room_id/id`,
`noted_date`, `temp`, `out/in`), zero missing values. Source: **"Temperature
Readings : IOT Devices"** by Atul Anand Jha
(Kaggle `atulanandjha/temperature-readings-iot-devices`), licensed
**LGPL-3.0**. The original analysis loaded it from a course-provider S3 URL;
that bucket no longer exists (verified 2026-12-04: S3 returns `NoSuchBucket`),
so the file here comes from the upstream Kaggle dataset. Identity was verified
against the original notebook's saved outputs (row count, columns, first/last
rows, and an exact reproduction of the saved monthly table under the original
parse) — see `data/README.md`. One discrepancy to note: both the Kaggle page
and the notebook text say "97,605 rows"; the file itself contains 97,606 data
rows.

## What I'd do next

1. Check the raw export for a sensor ID or location field that could explain
   the mid-September step — the `id` values look like export keys and may
   encode it.
2. Resample to daily means and test whether the mid-September jump is a level
   shift (e.g. changepoint test) rather than a gradual trend.
3. The 51 °C maximum needs no special treatment (see above), but the two
   coverage gaps (1–8 Oct, 6–16 Nov) mean any trend claim should be checked
   against daily, not monthly, aggregation.

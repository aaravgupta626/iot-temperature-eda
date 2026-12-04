"""Build iot_temperature_eda.ipynb from the cleaned analysis and execute it.

Run from the repo root with the shared venv:

    ~/workspace/github-repos/.venv/bin/python scripts/build_notebook.py

The notebook is executed in place with nbclient so every output is real.
The reusable pipeline lives in src/analysis.py; the notebook calls it so the
analysis and the module can never drift apart.
"""

import nbformat as nbf
from nbclient import NotebookClient
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NB_PATH = ROOT / "iot_temperature_eda.ipynb"

nb = nbf.v4.new_notebook()
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))


md("""
# IoT Temperature Readings — Time-Series EDA

**Question:** I have temperature readings from two IoT sensors — one inside a
room, one outside it — recorded over several months in 2018. As a quality
analyst testing the devices, I want to know: do the readings look sane, how do
indoor and outdoor temperatures move over time, which months were hottest and
coldest, and how much of the time did the sensors sit in each heat-index zone?

**Data:** 97,606 readings from an IoT device installed inside and outside an
"admin room" (Kaggle: *Temperature Readings : IOT Devices*, recorded with a
device provided by LimelightIT Research). The device was in alpha testing and
was uninstalled or shut off frequently, so coverage is uneven — September and
October hold ~80% of the rows. See `data/README.md` for provenance and the
verification that the bundled file is the same data the original analysis used.

**Method:** load and clean the data, parse the timestamps, engineer datetime
features, plot the indoor/outdoor series, aggregate by month, find the hottest
and coldest days, and classify every reading into a heat-index zone
(Green ≤ 32 °C, Yellow 33–41 °C, Orange 42–53 °C, Red ≥ 54 °C).

The reusable pipeline lives in `src/analysis.py`; this notebook calls it.

**One correction, up front:** the original 2020 run of this analysis parsed the
timestamps wrong (see §4), which scrambled the month of 45% of the rows and
produced hottest/coldest months that don't exist in the data. This notebook
reproduces the original steps, fixes the parse, and shows both sets of numbers
side by side. The heat-zone results are unaffected — they don't depend on dates.
""")

md("""
## 1. Load the data
""")

code("""
import pandas as pd
from src.analysis import (
    DATA_PATH, MONTHS, load_raw, prepare, monthly_stats, monthly_medians,
    extreme_days, zone_distribution, plot_timeseries,
)

df = load_raw(DATA_PATH)
df.tail()
""")

code("""
# 97,606 rows (the dataset description says 97,605; the file itself has 97,606
# data rows — a one-row discrepancy in the description, not in the data).
print(df.shape)
print(df.dtypes)
""")

md("""
## 2. Missing values

No missing values anywhere — nothing to impute or drop.
""")

code("""
df.isnull().sum()
""")

md("""
## 3. Drop the ID columns

`id` is unique per reading and `room_id/id` is a constant (`Room Admin`), so
neither carries any signal. Both go.
""")

code("""
df = df.drop(columns=['id', 'room_id/id'])
df.head()
""")

md("""
## 4. Parse the timestamps — and fix the original date bug

The raw timestamps look like `28-07-2018 07:06`. That is **day-first**
(`DD-MM-YYYY HH:MM`):

- The strings `28-07-2018` and `31-10-2018` appear in the file — neither can
  be month-first (there is no 28th or 31st month).
- The dataset's own description gives the recording period as
  "28-07-2018 to 08-12-2018", i.e. 28 July to 8 December 2018.

The original notebook called `pd.to_datetime` with **no format**. In 2020 that
silently parsed each string the way dateutil guessed — month-first whenever the
day was ≤ 12, day-first otherwise. So a reading stamped `01-11-2018` became
11 January, and `10-12-2018` became 10 December, while `28-07-2018` stayed
28 July. The result: the "year" the original analysis described (11 January –
10 December, months 1–12) never happened. The real span is 28 July –
8 December 2018, and February, May and June have no data at all.

How bad was it? Compare the two parses directly:
""")

code("""
raw_dates = pd.read_csv(DATA_PATH, usecols=['noted_date'])['noted_date']
mixed = pd.to_datetime(raw_dates, format='mixed')          # what the original did
correct = pd.to_datetime(raw_dates, format='%d-%m-%Y %H:%M')  # day-first, correct
print(f"rows whose date changes under the correct parse: {(mixed != correct).sum():,} of {len(raw_dates):,}")
print(f"original (mixed) range: {mixed.min()} to {mixed.max()}")
print(f"correct (day-first) range: {correct.min()} to {correct.max()}")
""")

md("""
45.4% of the rows land in the wrong month under the original parse. Every
monthly result in the original run — the monthly table, the hottest/coldest
months, the monthly plots — is built on those scrambled months. (On modern
pandas the original call doesn't even run: pandas 3 refuses to guess and
raises `ValueError`. The explicit format below is required, not cosmetic.)

The fix is one argument: parse with the explicit day-first format.
""")

code("""
df = prepare(df)
df.head()
""")

md("""
Sorted chronologically, the first reading is 28 July 2018 at 07:06 and the last
is 8 December 2018 at 09:30, covering 86 distinct dates.
""")

code("""
print(f"date range: {df['noted_date'].min()} to {df['noted_date'].max()}")
print(f"distinct dates: {df['noted_date'].dt.date.nunique()}")
print(f"indoor readings: {(df['out/in'] == 'In').sum():,} | outdoor: {(df['out/in'] == 'Out').sum():,}")
""")

md("""
## 5. Time-series plots

Indoor temperatures sit in a tight band (21–41 °C, mostly ~30 °C) all year —
the room buffers the weather, as expected. Outdoor readings swing much wider
(24–51 °C) and sit clearly higher from October onward. The two series track
each other only loosely: the indoor sensor is not just an echo of the outdoor
one, which is what you'd hope from a device test — the sensors are measuring
different environments, not duplicating each other.
""")

code("""
indoor = df[df['out/in'] == 'In']
outdoor = df[df['out/in'] == 'Out']
""")

code("""
import matplotlib.pyplot as plt
plt.style.use('ggplot')
plt.figure(figsize=(14, 4))
plt.title("Indoor temperature records")
plt.plot(indoor['noted_date'], indoor['temp'], 'c-', linewidth=0.5)
plt.xticks(rotation=45)
plt.show()
""")

code("""
plt.style.use('fivethirtyeight')
plt.figure(figsize=(14, 4))
plt.title("Outdoor temperature records")
plt.plot(outdoor['noted_date'], outdoor['temp'], 'r-', linewidth=0.5)
plt.xticks(rotation=45)
plt.show()
""")

code("""
plt.style.use('dark_background')
plt.figure(figsize=(14, 4))
plt.title("Indoor vs outdoor temperature records")
plt.plot(outdoor['noted_date'], outdoor['temp'], 'r--', linewidth=0.5, label='Outdoor')
plt.plot(indoor['noted_date'], indoor['temp'], 'c-', linewidth=0.5, label='Indoor')
plt.legend()
plt.xticks(rotation=45)
plt.show()
""")

md("""
The box plots tell the same story in aggregate: indoor readings cluster
tightly around 30–31 °C in every month, while outdoor readings spread widely
and shift upward in October–December. (The original monthly box plot labelled
the x-axis one month off — it set ticks at 1..12 while seaborn places the
boxes at 0..11. Fixed here by labelling the boxes that actually exist.)
""")

code("""
import seaborn as sns
# ggplot does not reset text.color, so the dark_background style used above
# would leave legend text white on a light background without this line.
plt.style.use('ggplot')
plt.rcParams['text.color'] = '#333333'
plt.figure(figsize=(10, 6))
sns.boxplot(x='Year', y='temp', hue='out/in', data=df)
plt.title("Temperature distribution, indoor vs outdoor (2018)")
plt.show()
""")

code("""
months_present = sorted(df['Month'].unique())
month_names = [MONTHS[m - 1] for m in months_present]
plt.figure(figsize=(12, 6))
sns.boxplot(x='Month', y='temp', hue='out/in', data=df)
plt.xticks(range(len(months_present)), labels=month_names, rotation=45)
plt.title("Monthly temperature distribution, indoor vs outdoor")
plt.show()
""")

md("""
## 6. Monthly aggregation — hottest and coldest months

Monthly mean / std / median / min / max, split indoor vs outdoor. Read the
median column: outdoor medians run 29–32 °C in July–mid-September, then step
up to ~42–48 °C from around 17 September and stay there through December,
while indoor medians stay at 29–32 °C throughout. September's monthly outdoor
median (29 °C) hides that within-month break — 38,074 of September's 42,740
rows fall before 17 September. That step-change in the outdoor sensor is the
most interesting pattern in the data. It is not a seasonal drift (it is a
step, not a slope), so it is worth flagging as a possible sensor relocation,
recalibration, or change in what "outside" meant, rather than weather. There
are also two long gaps with no readings at all: 1–8 October and 6–16 November.
""")

code("""
monthly_stats(df).round(3)
""")

code("""
med = monthly_medians(df)
med
""")

code("""
plt.figure(figsize=(12, 5))
plt.plot(month_names, med['In'], 'b--o', label='Indoor')
plt.plot(month_names, med['Out'], 'k--o', label='Outdoor')
plt.xlabel('Month')
plt.ylabel('Median temperature (°C)')
plt.title("Monthly median temperature, indoor vs outdoor")
plt.legend()
plt.xticks(rotation=45)
plt.show()
""")

code("""
import numpy as np
x = np.arange(len(months_present))
plt.figure(figsize=(12, 5))
plt.bar(x - 0.2, med['In'], width=0.4, label='Indoor')
plt.bar(x + 0.2, med['Out'], width=0.4, label='Outdoor')
plt.xlabel('Month')
plt.ylabel('Median temperature (°C)')
plt.title("Monthly median temperature, indoor vs outdoor")
plt.xticks(ticks=x, labels=month_names, rotation=30)
plt.legend()
plt.show()
""")

md("""
**Hottest and coldest months (corrected):** by overall monthly mean, October
is the hottest month (39.3 °C) and August the coldest (30.5 °C); by outdoor
median, November is hottest (40 °C) and September coldest (29 °C). Either way,
the original answer — "hottest February, May & October; coldest June" — is
wrong: February, May and June have no readings at all in the correctly parsed
data. The original October call survives only by accident (October really is
hot, but for the wrong reason — under the mis-parse, "October" was a mixture
of real October dates and mis-parsed dates from other months).

Note the thin months: July has only 154 readings over 4 days (28–31 July),
so its numbers are the least reliable. September (42,740) and October
(36,252) dominate the dataset.
""")

md("""
## 7. Hottest and coldest day of each month

The original notebook computed this as `groupby.max()['Day']` — the largest
day-*number* in the month — paired with the month's max temperature, whether
or not that temperature happened on that day. E.g. it reported January's
hottest day as "day 12, 48 °C" when the 48 °C reading was actually on the
11th. The table below uses the actual date of each extreme reading instead.
""")

code("""
extreme_days(df)
""")

md("""
The single hottest reading in the whole dataset is 51 °C, outdoors, on
30 September 2018; the coldest is 21 °C, indoors, on 3 December 2018. Every
month's hottest reading is outdoor and every month's coldest is indoor except
July and September, where the coldest reading is also outdoor — consistent
with the indoor sensor's buffering effect.
""")

md("""
## 8. Heat-index zones

Every reading is classified into a heat-index zone by temperature alone
(Green ≤ 32 °C, Yellow 33–41 °C, Orange 42–53 °C, Red ≥ 54 °C). Zones don't
depend on dates, so these numbers are identical to the original run — the one
original result that survives the correction untouched.
""")

code("""
zones = zone_distribution(df)
zones
""")

code("""
colors = {'Green': '#2ca02c', 'Yellow': '#e6c619', 'Orange': '#ff7f0e', 'Red': '#d62728'}
plt.figure(figsize=(8, 5))
plt.bar(zones.index, zones['readings'], color=[colors[z] for z in zones.index])
for i, (n, p) in enumerate(zip(zones['readings'], zones['percent'])):
    plt.text(i, n, f"{n:,}\\n({p:.2f}%)", ha='center', va='bottom')
plt.ylim(0, zones['readings'].max() * 1.18)
plt.ylabel('Readings')
plt.title("Heat-index zone distribution (97,606 readings)")
plt.show()
""")

md("""
No reading ever reaches the Red zone (≥ 54 °C) — the maximum is 51 °C. Yellow
is the most common zone at 43,542 readings (44.61%), followed closely by Green
at 41,657 (42.68%); Orange accounts for the remaining 12,407 (12.71%). So for
~57% of the recording period the sensors sat above the 32 °C "Green" band.
From a device-testing standpoint: the sensors recorded across the full Green–
Orange range with no gaps and no impossible values (nothing below 21 °C or
above 51 °C), and zero missing values — the data is messy in coverage but not
in quality.
""")

md("""
## 9. Save the plots

All figures above are written to `plots/` so they can be reused without
re-running the notebook.
""")

code("""
for path in plot_timeseries(df):
    print(path)
""")

md("""
## Findings

| Question | Original (2020) answer | Corrected answer |
|---|---|---|
| Recording period | 11 Jan – 10 Dec 2018 | **28 Jul – 8 Dec 2018** (86 days) |
| Hottest months | February, May, October | **October** (mean 39.3 °C); outdoor median highest in **November** (40 °C) |
| Coldest month | June | **August** (mean 30.5 °C); outdoor median lowest in **September** (29 °C) |
| Hottest reading | 51 °C (September) | 51 °C, outdoors, **30 Sep 2018** — same value, now on its real date |
| Coldest reading | 21 °C (March) | 21 °C, indoors, **3 Dec 2018** |
| Most common heat zone | Yellow, 43,542 (44.6%) | **Yellow, 43,542 (44.61%) — unchanged** |
| Heat zones | Yellow 44.6% / Green 42.7% / Orange 12.7% | **Yellow 44.61% / Green 42.68% / Orange 12.71% / Red 0%** |

What the data actually says: an indoor sensor that holds ~30 °C all year
against an outdoor sensor that swings 24–51 °C; a sharp ~13 °C step up in
outdoor medians around 17 September that looks like a sensor change rather
than weather; and 57% of readings above the 32 °C Green band with nothing
ever reaching Red.

What I'd do next: (1) check the raw export for a sensor ID or location field
that could explain the mid-September step — the `id` values look like export
keys and may encode it; (2) resample to daily means and test whether the
mid-September jump is a level shift (e.g. changepoint test) rather than a
gradual trend; (3) the 51 °C maximum (two readings, 30 September) sits at the
top of a smooth tail — 51 readings at 50 °C, 247 at 49 °C — so it is not a lone
outlier, and needs no special treatment.
""")

nb.cells = cells
nbf.write(nb, NB_PATH)
print(f"wrote {NB_PATH} ({len(cells)} cells)")

client = NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}})
client.execute()
nbf.write(nb, NB_PATH)
print("executed OK — outputs are real")

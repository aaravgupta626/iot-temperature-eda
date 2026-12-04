"""IoT temperature EDA — reusable analysis pipeline.

Loads the temperature readings, parses the timestamps, engineers datetime
features, computes monthly aggregates and heat-index zones, and produces the
plots used by the notebook. The notebook calls this module so the analysis
and the notebook can never drift apart.

The one thing this module does differently from the original 2020 run — and
the reason it exists as a module at all — is the date parsing. The raw
``noted_date`` strings are day-first (``DD-MM-YYYY HH:MM``); the original
notebook called ``pd.to_datetime`` with no format, which in 2020 silently
parsed them month-first wherever the day was <= 12. That scrambled the month
of 44,310 of 97,606 rows (45.4%) and invented months (February, May, June)
that do not exist in the data at all. See README.md for the full diagnosis.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "IOT-temp.csv"
PLOTS_DIR = ROOT / "plots"

# Raw timestamps are day-first: "28-07-2018 07:06" is 28 July 2018.
DATE_FORMAT = "%d-%m-%Y %H:%M"

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Heat-index bands from the India heat-stress table (°C).
# Green <= 32, Yellow 33–41, Orange 42–53, Red >= 54.
ZONE_EDGES = [32, 41, 53]
ZONE_LABELS = ["Green", "Yellow", "Orange", "Red"]


def load_raw(path: str | Path = DATA_PATH) -> pd.DataFrame:
    """Load the raw CSV exactly as stored (5 columns, 97,606 rows)."""
    return pd.read_csv(path)


def heat_zone(temp: pd.Series) -> pd.Series:
    """Label each temperature with its heat-index zone."""
    return pd.Series(
        np.select(
            [temp <= 32, temp <= 41, temp <= 53],
            ["Green", "Yellow", "Orange"],
            default="Red",
        ),
        index=temp.index,
    )


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the raw frame: drop ID columns, parse dates, add features.

    Steps (same as the original notebook, with the date parse fixed):
    1. Drop ``id`` and ``room_id/id`` — unique per reading, no analytic value;
       ``room_id/id`` is a constant ("Room Admin").
    2. Parse ``noted_date`` with the explicit day-first format.
    3. Sort chronologically.
    4. Add Year / Month / Day / Day Name / Hours / Minutes columns.
    5. Label every reading with its heat-index zone.
    """
    df = df.drop(columns=["id", "room_id/id"], errors="ignore").copy()
    df["noted_date"] = pd.to_datetime(df["noted_date"], format=DATE_FORMAT)
    df = df.sort_values("noted_date").reset_index(drop=True)
    dt = df["noted_date"].dt
    df["Year"] = dt.year
    df["Month"] = dt.month
    df["Day"] = dt.day
    df["Day Name"] = dt.day_name()
    df["Hours"] = dt.hour
    df["Minutes"] = dt.minute
    df["Heat_Index"] = heat_zone(df["temp"])
    return df


def monthly_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly mean / std / median / min / max temperature, split In vs Out."""
    return (
        df.groupby(["out/in", "Month"])["temp"]
        .agg(["mean", "std", "median", "min", "max", "count"])
    )


def monthly_medians(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly median temperature per location, months as rows."""
    return df.groupby(["Month", "out/in"])["temp"].median().unstack("out/in")


def extreme_days(df: pd.DataFrame) -> pd.DataFrame:
    """Hottest and coldest calendar day of each month, with the temperature.

    Unlike the original notebook — which reported ``groupby.max()["Day"]``,
    i.e. the largest day-*number* in the month, paired with the month's max
    temperature regardless of which day it fell on — this returns the actual
    date on which the extreme temperature was recorded.
    """
    rows = []
    for month, sub in df.groupby("Month"):
        hottest = sub.loc[sub["temp"].idxmax()]
        coldest = sub.loc[sub["temp"].idxmin()]
        rows.append(
            {
                "Month": int(month),
                "Hottest day": hottest["noted_date"].date(),
                "Hottest temp (°C)": int(hottest["temp"]),
                "Hottest location": hottest["out/in"],
                "Coldest day": coldest["noted_date"].date(),
                "Coldest temp (°C)": int(coldest["temp"]),
                "Coldest location": coldest["out/in"],
            }
        )
    return pd.DataFrame(rows).set_index("Month")


def zone_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Heat-zone counts and percentages (all four zones, Red included)."""
    counts = df["Heat_Index"].value_counts().reindex(ZONE_LABELS, fill_value=0)
    return pd.DataFrame(
        {"readings": counts, "percent": (counts / len(df) * 100).round(2)}
    )


def _light_style() -> None:
    """Apply the ggplot style and restore dark text.

    Matplotlib 3.11's ggplot style does not set ``text.color``, so switching
    back to it after ``dark_background`` leaves legend/tick text white on a
    light background. Reset it explicitly.
    """
    plt.style.use("ggplot")
    plt.rcParams["text.color"] = "#333333"


def plot_timeseries(df: pd.DataFrame, out_dir: str | Path = PLOTS_DIR) -> list[Path]:
    """Regenerate the time-series and box plots. Returns the files written."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    indoor = df[df["out/in"] == "In"]
    outdoor = df[df["out/in"] == "Out"]
    months_present = sorted(df["Month"].unique())
    month_names = [MONTHS[m - 1] for m in months_present]
    written: list[Path] = []

    def save(fig: plt.Figure, name: str) -> None:
        path = out_dir / name
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        written.append(path)

    _light_style()
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(indoor["noted_date"], indoor["temp"], "c-", linewidth=0.5)
    ax.set_title("Indoor temperature records")
    ax.set_ylabel("Temperature (°C)")
    fig.autofmt_xdate(rotation=45)
    save(fig, "indoor_timeseries.png")

    plt.style.use("fivethirtyeight")
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(outdoor["noted_date"], outdoor["temp"], "r-", linewidth=0.5)
    ax.set_title("Outdoor temperature records")
    ax.set_ylabel("Temperature (°C)")
    fig.autofmt_xdate(rotation=45)
    save(fig, "outdoor_timeseries.png")

    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(outdoor["noted_date"], outdoor["temp"], "r--", linewidth=0.5, label="Outdoor")
    ax.plot(indoor["noted_date"], indoor["temp"], "c-", linewidth=0.5, label="Indoor")
    ax.set_title("Indoor vs outdoor temperature records")
    ax.set_ylabel("Temperature (°C)")
    ax.legend()
    fig.autofmt_xdate(rotation=45)
    save(fig, "indoor_vs_outdoor_timeseries.png")

    _light_style()
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.boxplot(x="Year", y="temp", hue="out/in", data=df, ax=ax)
    ax.set_title("Temperature distribution, indoor vs outdoor (2018)")
    ax.set_ylabel("Temperature (°C)")
    save(fig, "temp_boxplot_year.png")

    # Monthly box plot. The original set xticks at 1..12 while seaborn places
    # the boxes at 0..11, shifting every month label by one; fixed here by
    # labelling the boxes that actually exist.
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.boxplot(x="Month", y="temp", hue="out/in", data=df, ax=ax)
    ax.set_xticks(range(len(months_present)))
    ax.set_xticklabels(month_names, rotation=45)
    ax.set_title("Monthly temperature distribution, indoor vs outdoor")
    ax.set_ylabel("Temperature (°C)")
    save(fig, "temp_boxplot_monthly.png")

    med = monthly_medians(df)
    _light_style()
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(month_names, med["In"], "b--o", label="Indoor")
    ax.plot(month_names, med["Out"], "k--o", label="Outdoor")
    ax.set_xlabel("Month")
    ax.set_ylabel("Median temperature (°C)")
    ax.set_title("Monthly median temperature, indoor vs outdoor")
    ax.legend()
    plt.setp(ax.get_xticklabels(), rotation=45)
    save(fig, "monthly_median_line.png")

    x = np.arange(len(months_present))
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(x - 0.2, med["In"], width=0.4, label="Indoor")
    ax.bar(x + 0.2, med["Out"], width=0.4, label="Outdoor")
    ax.set_xticks(x)
    ax.set_xticklabels(month_names, rotation=30)
    ax.set_xlabel("Month")
    ax.set_ylabel("Median temperature (°C)")
    ax.set_title("Monthly median temperature, indoor vs outdoor")
    ax.legend()
    save(fig, "monthly_median_bar.png")

    zones = zone_distribution(df)
    _light_style()
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = {"Green": "#2ca02c", "Yellow": "#e6c619", "Orange": "#ff7f0e", "Red": "#d62728"}
    ax.bar(
        zones.index,
        zones["readings"],
        color=[colors[z] for z in zones.index],
    )
    for i, (n, p) in enumerate(zip(zones["readings"], zones["percent"])):
        ax.text(i, n, f"{n:,}\n({p:.2f}%)", ha="center", va="bottom")
    ax.set_ylim(0, zones["readings"].max() * 1.18)
    ax.set_ylabel("Readings")
    ax.set_title("Heat-index zone distribution (97,606 readings)")
    save(fig, "heat_zones.png")

    return written


if __name__ == "__main__":
    raw = load_raw()
    print(f"raw: {raw.shape[0]:,} rows x {raw.shape[1]} columns")
    print(f"missing values: {raw.isnull().sum().sum()}")
    df = prepare(raw)
    print(f"date range: {df['noted_date'].min()} to {df['noted_date'].max()}")
    print(f"distinct dates: {df['noted_date'].dt.date.nunique()}")
    print()
    print(monthly_stats(df).round(3).to_string())
    print()
    print(monthly_medians(df).to_string())
    print()
    print(extreme_days(df).to_string())
    print()
    print(zone_distribution(df).to_string())
    print()
    for path in plot_timeseries(df):
        print("wrote", path)

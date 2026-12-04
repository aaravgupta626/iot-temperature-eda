# Data

`IOT-temp.csv` - 97,606 temperature readings, 5 columns, no missing values.

| Column | Meaning |
|---|---|
| `id` | Unique ID for each reading (e.g. `__export__.temp_log_91076_7fbd08ca`) |
| `room_id/id` | Room the device was installed in - always `Room Admin` |
| `noted_date` | Date and time of the reading, day-first format `DD-MM-YYYY HH:MM` |
| `temp` | Temperature reading (°C, whole degrees, 21–51) |
| `out/in` | Whether the reading came from the device inside (`In`) or outside (`Out`) the room |

20,345 readings are indoor, 77,261 outdoor. The readings span 28 July – 8 December
2018 (86 distinct dates; the device was uninstalled or shut off frequently, so
coverage is uneven - September and October hold ~80% of the rows).

## Provenance

The dataset is **"Temperature Readings : IOT Devices"** by Atul Anand Jha
(Kaggle: `atulanandjha/temperature-readings-iot-devices`), recorded with a
device provided by LimelightIT Research. The dataset is licensed under the
**GNU Lesser General Public License 3.0** (per the Kaggle dataset metadata).

The original analysis loaded it from a course-provider S3 URL; that bucket no
longer exists (verified 2026-12-04: S3 returns `NoSuchBucket`), so the file
bundled here was downloaded from the upstream Kaggle dataset instead - `scripts/download_data.py` reproduces the
download.

Identity was verified against the original notebook's saved outputs before
use, and it is the **same file**, not a lookalike:

- 97,606 rows, 5 columns, zero missing values (the Kaggle page and the
  notebook text both say "97,605 rows"; the file itself contains 97,606 data
  rows - a one-row discrepancy in both descriptions).
- First rows in file order: `08-12-2018 09:30, 29 °C, In`; last rows:
  `28-07-2018 07:06, 31 °C, In` - matching the notebook's saved `head`/`tail`.
- Re-running the original (uncorrected, mixed-format) date parse reproduces
  the notebook's saved monthly table **exactly** (every mean/std/min/max to 6
  decimal places) and the heat-zone counts exactly (Yellow 43,542; Green
  41,657; Orange 12,407).

MD5 of the bundled file: `47d429ed7c76c81352b85aa810b3d8b1`

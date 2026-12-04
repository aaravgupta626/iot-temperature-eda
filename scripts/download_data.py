"""Download the IoT temperature dataset from its upstream Kaggle source.

    python scripts/download_data.py

Downloads ``atulanandjha/temperature-readings-iot-devices`` via the public
Kaggle dataset-download endpoint and extracts ``IOT-temp.csv`` into ``data/``.
No Kaggle credentials are needed for this public dataset (verified
2026-12-04). The downloaded file's MD5 should be
``47d429ed7c76c81352b85aa810b3d8b1``; the script checks it and fails loudly on
a mismatch.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
URL = "https://www.kaggle.com/api/v1/datasets/download/atulanandjha/temperature-readings-iot-devices"
EXPECTED_MD5 = "47d429ed7c76c81352b85aa810b3d8b1"
FILENAME = "IOT-temp.csv"


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    target = DATA_DIR / FILENAME
    print(f"downloading {URL} ...")
    req = urllib.request.Request(URL, headers={"User-Agent": "iot-temperature-eda/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    tmp_zip = DATA_DIR / "_download.zip"
    tmp_zip.write_bytes(data)
    with zipfile.ZipFile(tmp_zip) as zf:
        zf.extract(FILENAME, DATA_DIR)
    tmp_zip.unlink()
    digest = md5(target)
    print(f"wrote {target} ({target.stat().st_size:,} bytes, md5 {digest})")
    if digest != EXPECTED_MD5:
        print(
            f"ERROR: md5 mismatch - expected {EXPECTED_MD5}. "
            "The upstream file may have changed; verify before using it.",
            file=sys.stderr,
        )
        sys.exit(1)
    print("md5 matches the bundled file.")


if __name__ == "__main__":
    main()

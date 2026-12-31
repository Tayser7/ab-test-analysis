"""Fetch the Cookie Cats experiment file into data/.

The file is the public release of Tactile Entertainment's gate experiment,
mirrored on GitHub. One row per player, with the arm they were randomised into,
how many rounds they played in the first 14 days, and whether they came back
after one day and after seven.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

URL = (
    "https://raw.githubusercontent.com/yfsui/"
    "Mobile-Games-AB-Testing-Project/master/cookie_cats.csv"
)
DATA = Path(__file__).resolve().parent / "data" / "cookie_cats.csv"


def main() -> None:
    DATA.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(URL, timeout=60) as response:
        payload = response.read()
    DATA.write_bytes(payload)
    print(f"{DATA} {len(payload):,} bytes")


if __name__ == "__main__":
    main()

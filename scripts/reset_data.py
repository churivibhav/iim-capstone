"""Restore the demo bank data in data/ from the pristine copies in data/seed/."""

import shutil
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

for seed in sorted((DATA_DIR / "seed").glob("*.csv")):
    shutil.copy(seed, DATA_DIR / seed.name)
    print(f"reset {seed.name}")

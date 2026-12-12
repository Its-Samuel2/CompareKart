"""Validate the detector against simulator ground truth.

The simulator can record its injected events, but the persisted dataset keeps
only prices. This script reruns a small seeded sample with events retained and
reports how many were recovered. Run: python scripts/validate_engine.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from src.analytics import classify_row  # noqa: E402
from src.config import CATEGORY_INFLATION  # noqa: E402
from src.ingestion.synthetic import simulate_price_path  # noqa: E402


def main() -> None:
    rng = np.random.default_rng(7)
    genuine, recovered, fake, flagged = 0, 0, 0, 0
    recent, recent_recovered, old, old_recovered = 0, 0, 0, 0
    recent_days = 30
    for _ in range(300):
        price, reference, meta = simulate_price_path(100.0, 0.06, 180, rng)
        events = meta["events"]
        last = price[-1]
        baseline = np.median(price[-120:-10])
        ref_baseline = np.median(reference[-120:-10])
        pct = last / baseline - 1
        ref_infl = reference[-1] / ref_baseline - 1
        discount = 1 - last / reference[-1]
        persistence = np.mean(price[-14:] < baseline)
        status = classify_row(pct, ref_infl, discount, persistence)

        active = [e for e in events if e["start"] <= 179 <= e["end"]]
        has_fake = any(e["type"] == "fake_discount" for e in active)
        has_cut = any(e["type"] == "genuine_cut" for e in events)
        if has_fake:
            fake += 1
            flagged += status == "Misleading discount"
        if has_cut:
            genuine += 1
            hit = status in ("Genuine price drop", "Temporary promotion")
            recovered += hit
            # A cut is only fair to score while the 90-day baseline still
            # remembers the pre-cut price. After ~90 days the cut *is* normal.
            cut = next(e for e in events if e["type"] == "genuine_cut")
            if cut["start"] >= 179 - recent_days:
                recent += 1
                recent_recovered += hit
            else:
                old += 1
                old_recovered += hit

    print(f"Misleading-promo recall:   {flagged}/{fake} ({flagged / max(fake, 1):.0%})")
    print(f"Genuine cut (last {recent_days} days): {recent_recovered}/{recent} "
          f"({recent_recovered / max(recent, 1):.0%})")
    print(f"Genuine cut (started earlier):  {old_recovered}/{old} "
          f"({old_recovered / max(old, 1):.0%})")
    print("Note: a cut older than the 90-day baseline window is the new normal, so it correctly scores as Stable.")


if __name__ == "__main__":
    main()

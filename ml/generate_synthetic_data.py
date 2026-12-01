"""Generate a realistic 14-day longitudinal synthetic student wellness dataset.

Creates 50 simulated students x 14 days (700 records) across 4 non-diagnostic
self-management pattern profiles with multi-day carry-over correlations
(e.g., consecutive low-sleep nights driving lower energy/focus and higher tension).

Usage (from repo root on Windows):
    backend\\.venv\\Scripts\\python.exe ml\\generate_synthetic_data.py
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT_PATH = Path(__file__).resolve().parent / "data" / "synthetic_student_wellness.csv"

PATTERN_PROFILES: tuple[str, ...] = (
    "Stable",
    "Under-slept + Anxious",
    "Exam-week Fog",
    "High Burden + Low Focus",
)


def _clamp_1_to_5(value: float) -> int:
    return int(np.clip(np.rint(value), 1, 5))


def generate_dataset(
    num_students: int = 50,
    num_days: int = 14,
    seed: int = 42,
) -> pd.DataFrame:
    """Simulate 14-day student check-in trajectories with multi-day correlations."""
    rng = np.random.default_rng(seed)
    start_date = date.today() - timedelta(days=num_days - 1)
    rows: list[dict[str, object]] = []

    for idx in range(num_students):
        student_id = f"sim_student_{idx + 1:03d}"
        # Assign primary trajectory archetype (balanced across the 4 patterns)
        archetype = PATTERN_PROFILES[idx % len(PATTERN_PROFILES)]

        # Set B personal baseline traits (non-diagnostic self-reflection scores)
        if archetype == "Stable":
            pss10_base = int(rng.integers(10, 18))
            pa_base = int(rng.integers(17, 23))
            na_base = int(rng.integers(7, 12))
            psqi_base = int(rng.integers(2, 6))
        elif archetype == "Under-slept + Anxious":
            pss10_base = int(rng.integers(20, 29))
            pa_base = int(rng.integers(12, 18))
            na_base = int(rng.integers(13, 20))
            psqi_base = int(rng.integers(8, 14))
        elif archetype == "Exam-week Fog":
            pss10_base = int(rng.integers(16, 25))
            pa_base = int(rng.integers(13, 19))
            na_base = int(rng.integers(10, 16))
            psqi_base = int(rng.integers(6, 11))
        else:  # High Burden + Low Focus
            pss10_base = int(rng.integers(24, 34))
            pa_base = int(rng.integers(9, 15))
            na_base = int(rng.integers(14, 22))
            psqi_base = int(rng.integers(7, 13))

        sleep_hours_hist: list[float] = []
        sleep_qual_hist: list[float] = []
        prev_energy = 3.2
        prev_anxiety = 2.5

        for day_idx in range(num_days):
            current_date = start_date + timedelta(days=day_idx)

            # Archetype-specific sleep generation with multi-day streaks
            if archetype == "Stable":
                raw_sleep_h = 4.0 + rng.normal(0.0, 0.55)
                raw_sleep_q = 4.1 + rng.normal(0.0, 0.50)
            elif archetype == "Under-slept + Anxious":
                # Multi-day sleep dips around days 3..6 and 10..13
                dip = -0.8 if (2 <= day_idx <= 5 or 9 <= day_idx <= 12) else 0.1
                raw_sleep_h = 2.3 + dip + rng.normal(0.0, 0.45)
                raw_sleep_q = 2.2 + dip * 0.8 + rng.normal(0.0, 0.45)
            elif archetype == "Exam-week Fog":
                # First half moderate, second half (days 7..13) steeper exam crunch
                crunch = -0.9 if day_idx >= 7 else 0.4
                raw_sleep_h = 3.1 + crunch + rng.normal(0.0, 0.50)
                raw_sleep_q = 3.0 + crunch * 0.9 + rng.normal(0.0, 0.45)
            else:  # High Burden + Low Focus
                raw_sleep_h = 2.6 + rng.normal(0.0, 0.60)
                raw_sleep_q = 2.4 + rng.normal(0.0, 0.55)

            sleep_h = _clamp_1_to_5(raw_sleep_h)
            sleep_q = _clamp_1_to_5(raw_sleep_q)
            sleep_hours_hist.append(float(sleep_h))
            sleep_qual_hist.append(float(sleep_q))

            # 3-day rolling sleep context drives energy, focus, and tension carry-over
            recent_3d_sleep = float(np.mean(sleep_hours_hist[-3:]))
            recent_3d_qual = float(np.mean(sleep_qual_hist[-3:]))
            sleep_deficit = max(0.0, 3.5 - recent_3d_sleep)
            qual_bonus = (recent_3d_qual - 3.0) * 0.45

            burden_factor = (pss10_base - 18.0) / 10.0

            raw_energy = (
                2.7
                + 0.35 * prev_energy * 0.4
                + qual_bonus
                - 0.70 * sleep_deficit
                - 0.35 * max(0.0, burden_factor)
                + rng.normal(0.0, 0.40)
            )
            if archetype == "High Burden + Low Focus":
                raw_energy -= 0.45

            raw_anxiety = (
                2.2
                + 0.25 * prev_anxiety
                + 0.75 * sleep_deficit
                + 0.55 * max(0.0, burden_factor)
                + rng.normal(0.0, 0.40)
            )
            if archetype == "Under-slept + Anxious":
                raw_anxiety += 0.65
            elif archetype == "Exam-week Fog" and day_idx >= 7:
                raw_anxiety += 0.45

            raw_focus = (
                3.1
                + 0.40 * (raw_energy - 3.0)
                - 0.45 * max(0.0, raw_anxiety - 2.8)
                - 0.40 * sleep_deficit
                + rng.normal(0.0, 0.40)
            )
            if archetype == "Exam-week Fog" and day_idx >= 7:
                raw_focus -= 0.60
            elif archetype == "High Burden + Low Focus":
                raw_focus -= 0.75

            energy = _clamp_1_to_5(raw_energy)
            focus = _clamp_1_to_5(raw_focus)
            anxiety = _clamp_1_to_5(raw_anxiety)

            prev_energy = float(energy)
            prev_anxiety = float(anxiety)

            # Assign day-level label consistently from trajectory + multi-day state
            if archetype == "Exam-week Fog" and day_idx < 5 and recent_3d_sleep >= 3.0 and anxiety <= 2:
                day_label = "Stable"
            else:
                day_label = archetype

            rows.append(
                {
                    "student_id": student_id,
                    "day_index": day_idx + 1,
                    "date": current_date.isoformat(),
                    "pss10_baseline": pss10_base,
                    "ipanas_pa_baseline": pa_base,
                    "ipanas_na_baseline": na_base,
                    "psqi_baseline": psqi_base,
                    "sleep_hours": sleep_h,
                    "sleep_quality": sleep_q,
                    "energy": energy,
                    "focus": focus,
                    "anxiety": anxiety,
                    "pattern_label": day_label,
                }
            )

    return pd.DataFrame(rows)


def main() -> None:
    df = generate_dataset(num_students=50, num_days=14, seed=42)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"Saved synthetic dataset to: {OUTPUT_PATH}")
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns ({df['student_id'].nunique()} students)")
    print("\nPattern label distribution:")
    print(df["pattern_label"].value_counts().to_string())


if __name__ == "__main__":
    main()

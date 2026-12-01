import numpy as np
import pandas as pd

from app.models.wellness import BaselineAssessment, DailyCheckin
from app.schemas.wellness import FeatureSnapshot

METRIC_COLUMNS = ["sleep_hours", "sleep_quality", "energy", "focus", "anxiety"]


class FeatureEngine:
    """Computes rolling wellness metrics and personal baseline deviations using Pandas/NumPy."""

    @staticmethod
    def _baseline_reference_1_to_5(baseline: BaselineAssessment | None) -> dict[str, float]:
        """Map Set B baseline scores onto 1..5 reference levels for deviation tracking."""
        if baseline is None:
            return {
                "sleep_hours": 3.0,
                "sleep_quality": 3.0,
                "energy": 3.0,
                "focus": 3.0,
                "anxiety": 3.0,
            }

        # Higher PSQI (0..21) indicates poorer baseline sleep; invert onto 1..5.
        sleep_ref = float(np.clip(5.0 - (baseline.psqi_score / 21.0) * 4.0, 1.0, 5.0))
        # Higher I-PANAS-SF Positive Affect (5..25) maps to higher energy/focus reference.
        pa_ref = float(np.clip(1.0 + ((baseline.ipanas_pa_score - 5.0) / 20.0) * 4.0, 1.0, 5.0))
        # Higher PSS-10 (0..40) and Negative Affect (5..25) map to higher baseline tension.
        pss_norm = baseline.pss10_score / 40.0
        na_norm = (baseline.ipanas_na_score - 5.0) / 20.0
        tension_ref = float(np.clip(1.0 + ((pss_norm + na_norm) / 2.0) * 4.0, 1.0, 5.0))

        return {
            "sleep_hours": round(sleep_ref, 3),
            "sleep_quality": round(sleep_ref, 3),
            "energy": round(pa_ref, 3),
            "focus": round(pa_ref, 3),
            "anxiety": round(tension_ref, 3),
        }

    def compute(
        self,
        checkins: list[DailyCheckin],
        baseline: BaselineAssessment | None = None,
    ) -> FeatureSnapshot:
        """Compute 1-day, 3-day rolling, 7-day rolling, and baseline-deviation features."""
        if not checkins:
            raise ValueError("FeatureEngine requires at least one DailyCheckin record.")

        ordered = sorted(checkins, key=lambda c: (c.checkin_date, c.created_at, c.id))
        records = [
            {
                "checkin_date": item.checkin_date,
                "sleep_hours": float(item.sleep_hours),
                "sleep_quality": float(item.sleep_quality),
                "energy": float(item.energy),
                "focus": float(item.focus),
                "anxiety": float(item.anxiety),
            }
            for item in ordered
        ]

        df = pd.DataFrame(records)
        latest_row = df.iloc[-1]
        latest_values = {col: round(float(latest_row[col]), 3) for col in METRIC_COLUMNS}

        rolling_3d_df = df[METRIC_COLUMNS].rolling(window=3, min_periods=1).mean()
        rolling_7d_df = df[METRIC_COLUMNS].rolling(window=7, min_periods=1).mean()

        rolling_3d_avg = {
            col: round(float(rolling_3d_df[col].iloc[-1]), 3) for col in METRIC_COLUMNS
        }
        rolling_7d_avg = {
            col: round(float(rolling_7d_df[col].iloc[-1]), 3) for col in METRIC_COLUMNS
        }

        baseline_ref = self._baseline_reference_1_to_5(baseline)
        baseline_deviation = {
            col: round(float(latest_values[col] - baseline_ref[col]), 3)
            for col in METRIC_COLUMNS
        }

        return FeatureSnapshot(
            history_days=len(df),
            latest_values=latest_values,
            rolling_3d_avg=rolling_3d_avg,
            rolling_7d_avg=rolling_7d_avg,
            baseline_deviation=baseline_deviation,
        )

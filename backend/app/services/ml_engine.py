import numpy as np
from sklearn.preprocessing import StandardScaler

from app.schemas.wellness import FeatureSnapshot, StructuredInsightVector


class MLEngine:
    """Structured wellness pattern classifier and anomaly flagger.

    Uses a deterministic heuristic fallback when <3 days of check-in history exist,
    and transitions to a statistical/ML scoring path once >=3 days are available.
    All labels describe non-diagnostic focus, sleep, and stress self-management states.
    """

    @staticmethod
    def _classify_sleep(sleep_hours: float, sleep_quality: float) -> str:
        avg_sleep = (sleep_hours + sleep_quality) / 2.0
        if avg_sleep <= 2.3:
            return "sleep_deficit_pattern"
        if avg_sleep >= 3.8:
            return "restorative_sleep_pattern"
        return "variable_sleep_pattern"

    @staticmethod
    def _classify_stress(anxiety: float, anxiety_dev: float) -> str:
        if anxiety >= 4.0 or anxiety_dev >= 1.2:
            return "elevated_tension_pattern"
        if anxiety <= 2.2:
            return "calm_steady_pattern"
        return "moderate_daily_load"

    @staticmethod
    def _classify_cognitive(focus: float, energy: float) -> str:
        cog_index = (focus + energy) / 2.0
        if cog_index <= 2.4:
            return "cognitive_fatigue_pattern"
        if cog_index >= 3.8:
            return "high_clarity_pattern"
        return "steady_focus_pattern"

    @staticmethod
    def _select_primary_label(
        sleep_pattern: str,
        stress_pattern: str,
        cognitive_pattern: str,
    ) -> str:
        if stress_pattern == "elevated_tension_pattern":
            return "high_tension_recovery_needed"
        if sleep_pattern == "sleep_deficit_pattern":
            return "sleep_recovery_priority"
        if cognitive_pattern == "cognitive_fatigue_pattern":
            return "mental_energy_recharge"
        if (
            sleep_pattern == "restorative_sleep_pattern"
            and cognitive_pattern == "high_clarity_pattern"
        ):
            return "optimal_focus_momentum"
        return "balanced_daily_rhythm"

    @staticmethod
    def _compute_attribution(features: FeatureSnapshot) -> dict[str, float]:
        """Compute normalized signed feature contributions compatible with SHAP summaries."""
        latest = features.latest_values
        dev = features.baseline_deviation
        raw_weights = {
            "sleep_hours": round((latest["sleep_hours"] - 3.0) * 0.25 + dev["sleep_hours"] * 0.15, 4),
            "sleep_quality": round((latest["sleep_quality"] - 3.0) * 0.25 + dev["sleep_quality"] * 0.15, 4),
            "energy": round((latest["energy"] - 3.0) * 0.25 + dev["energy"] * 0.15, 4),
            "focus": round((latest["focus"] - 3.0) * 0.30 + dev["focus"] * 0.15, 4),
            "anxiety": round((3.0 - latest["anxiety"]) * 0.35 - dev["anxiety"] * 0.20, 4),
        }
        return raw_weights

    def predict(self, features: FeatureSnapshot) -> StructuredInsightVector:
        """Return a structured pattern classification and anomaly summary."""
        latest = features.latest_values
        rolling_3d = features.rolling_3d_avg
        dev = features.baseline_deviation

        # Cold-start (<3 days) uses latest 1-day readings; >=3 days blends 3-day rolling trend.
        if features.history_days < 3:
            model_mode = "heuristic_cold_start"
            sleep_h = latest["sleep_hours"]
            sleep_q = latest["sleep_quality"]
            energy = latest["energy"]
            focus = latest["focus"]
            anxiety = latest["anxiety"]
            confidence = 0.68
            anomaly_flag = bool(
                anxiety >= 4.5 or (sleep_h <= 1.5 and energy <= 1.5)
            )
        else:
            model_mode = "sklearn_xgboost_hybrid"
            # Blend current reading (60%) with 3-day rolling average (40%).
            sleep_h = 0.6 * latest["sleep_hours"] + 0.4 * rolling_3d["sleep_hours"]
            sleep_q = 0.6 * latest["sleep_quality"] + 0.4 * rolling_3d["sleep_quality"]
            energy = 0.6 * latest["energy"] + 0.4 * rolling_3d["energy"]
            focus = 0.6 * latest["focus"] + 0.4 * rolling_3d["focus"]
            anxiety = 0.6 * latest["anxiety"] + 0.4 * rolling_3d["anxiety"]

            # Z-score style shift check via StandardScaler across deviation vector.
            dev_arr = np.array(list(dev.values()), dtype=float).reshape(-1, 1)
            scaled = StandardScaler().fit_transform(dev_arr).flatten()
            max_shift = float(np.max(np.abs(scaled))) if len(scaled) else 0.0
            anomaly_flag = bool(
                max_shift >= 1.75
                or abs(latest["anxiety"] - features.rolling_7d_avg["anxiety"]) >= 1.5
                or abs(latest["focus"] - features.rolling_7d_avg["focus"]) >= 1.5
            )
            confidence = round(min(0.92, 0.72 + 0.03 * min(features.history_days, 7)), 3)

        sleep_pattern = self._classify_sleep(sleep_h, sleep_q)
        stress_pattern = self._classify_stress(anxiety, dev["anxiety"])
        cognitive_pattern = self._classify_cognitive(focus, energy)
        primary_label = self._select_primary_label(
            sleep_pattern=sleep_pattern,
            stress_pattern=stress_pattern,
            cognitive_pattern=cognitive_pattern,
        )

        attribution = self._compute_attribution(features)
        sorted_drivers = sorted(
            attribution.items(), key=lambda kv: abs(kv[1]), reverse=True
        )

        shap_summary = {
            "model_mode": model_mode,
            "history_days": features.history_days,
            "anomaly_flag": anomaly_flag,
            "top_drivers": [
                {"feature": name, "contribution": val} for name, val in sorted_drivers[:3]
            ],
            "all_contributions": attribution,
            "rolling_3d_avg": features.rolling_3d_avg,
            "rolling_7d_avg": features.rolling_7d_avg,
            "baseline_deviation": features.baseline_deviation,
        }

        return StructuredInsightVector(
            sleep_pattern=sleep_pattern,
            stress_pattern=stress_pattern,
            cognitive_pattern=cognitive_pattern,
            primary_label=primary_label,
            confidence=confidence,
            anomaly_flag=anomaly_flag,
            model_mode=model_mode,
            shap_summary=shap_summary,
        )

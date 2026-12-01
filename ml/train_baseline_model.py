"""Train baseline non-diagnostic student wellness pattern classifiers.

Uses user-grouped splitting (`GroupShuffleSplit` on `student_id`) so no student's
days ever leak across train and test folds. Evaluates RandomForestClassifier and
LogisticRegression, prints precision/recall/F1 and confusion matrices, and saves
the winning artifact bundle with `joblib`.

Usage (from repo root on Windows):
    backend\\.venv\\Scripts\\python.exe ml\\train_baseline_model.py
"""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ML_DIR = Path(__file__).resolve().parent
DATA_PATH = ML_DIR / "data" / "synthetic_student_wellness.csv"
ARTIFACT_PATH = ML_DIR / "artifacts" / "baseline_pattern_classifier.joblib"

DAILY_METRICS = ["sleep_hours", "sleep_quality", "energy", "focus", "anxiety"]
BASELINE_COLS = [
    "pss10_baseline",
    "ipanas_pa_baseline",
    "ipanas_na_baseline",
    "psqi_baseline",
]


def engineer_grouped_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Compute per-student rolling 3d/7d features without cross-student leakage."""
    ordered = df.sort_values(["student_id", "day_index"]).reset_index(drop=True)
    feature_cols = list(DAILY_METRICS) + list(BASELINE_COLS)

    for col in DAILY_METRICS:
        col_3d = f"{col}_3d_avg"
        col_7d = f"{col}_7d_avg"
        ordered[col_3d] = ordered.groupby("student_id")[col].transform(
            lambda s: s.rolling(window=3, min_periods=1).mean()
        )
        ordered[col_7d] = ordered.groupby("student_id")[col].transform(
            lambda s: s.rolling(window=7, min_periods=1).mean()
        )
        feature_cols.extend([col_3d, col_7d])

    return ordered, feature_cols


def evaluate_model(
    name: str,
    estimator: object,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    labels: list[str],
) -> dict[str, object]:
    """Print precision, recall, F1-score, and confusion matrix for a trained model."""
    y_pred = estimator.predict(X_test)  # type: ignore[attr-defined]
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="macro", zero_division=0
    )
    weighted_f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    print(f"\n==================== {name} ====================")
    print(f"Macro Precision: {macro_p:.4f} | Macro Recall: {macro_r:.4f} | Macro F1: {macro_f1:.4f}")
    print(f"Weighted F1:     {weighted_f1:.4f}")
    print("\nPer-Class Report:")
    print(classification_report(y_test, y_pred, labels=labels, digits=4, zero_division=0))
    print("Confusion Matrix (rows=true, cols=pred):")
    cm_df = pd.DataFrame(cm, index=labels, columns=labels)
    print(cm_df.to_string())

    return {
        "model_name": name,
        "macro_precision": float(macro_p),
        "macro_recall": float(macro_r),
        "macro_f1": float(macro_f1),
        "weighted_f1": weighted_f1,
        "confusion_matrix": cm.tolist(),
    }


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {DATA_PATH}. Run `ml/generate_synthetic_data.py` first."
        )

    raw_df = pd.read_csv(DATA_PATH)
    featured_df, feature_cols = engineer_grouped_features(raw_df)

    X = featured_df[feature_cols]
    y = featured_df["pattern_label"]
    groups = featured_df["student_id"]
    labels = sorted(y.unique().tolist())

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups=groups))

    train_students = set(groups.iloc[train_idx])
    test_students = set(groups.iloc[test_idx])
    assert train_students.isdisjoint(test_students), "Student leakage detected across splits!"

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    print(
        f"GroupShuffleSplit complete: "
        f"{len(train_students)} train students ({len(X_train)} rows), "
        f"{len(test_students)} test students ({len(X_test)} rows)"
    )

    candidates = {
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=3,
            class_weight="balanced",
            random_state=42,
        ),
        "LogisticRegression": Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    best_name = ""
    best_model = None
    best_score = -1.0
    all_metrics: dict[str, dict[str, object]] = {}

    for model_name, model in candidates.items():
        model.fit(X_train, y_train)
        metrics = evaluate_model(
            name=model_name,
            estimator=model,
            X_test=X_test,
            y_test=y_test,
            labels=labels,
        )
        all_metrics[model_name] = metrics
        macro_f1 = float(metrics["macro_f1"])  # type: ignore[arg-type]
        if macro_f1 > best_score:
            best_score = macro_f1
            best_name = model_name
            best_model = model

    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    artifact_bundle = {
        "model_name": best_name,
        "estimator": best_model,
        "feature_columns": feature_cols,
        "labels": labels,
        "evaluation": all_metrics,
        "split_strategy": "GroupShuffleSplit(test_size=0.2, group=student_id)",
    }
    joblib.dump(artifact_bundle, ARTIFACT_PATH)
    print(f"\nSaved best baseline artifact ({best_name}, Macro F1={best_score:.4f}) to: {ARTIFACT_PATH}")


if __name__ == "__main__":
    main()

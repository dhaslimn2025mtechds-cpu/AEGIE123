
"""
AEGIE Phase II - Calibration Readiness Checker

Purpose:
- Check evaluation feature quality.
- Check AI annotation alignment.
- Check genuine human reference labels.
- Check calibrated model availability.
- Check frozen TEST evaluation artifacts.

This is a READ-ONLY diagnostic.
It does not modify datasets, annotations, or model files.
It does not generate or train scores.
"""

from pathlib import Path
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent

DATASET_PATH = ROOT / "data" / "development_dataset.csv"
FEATURE_PATH = ROOT / "data" / "development_evaluation_features.csv"
ANNOTATION_PATH = ROOT / "data" / "ai_annotations_v2.csv"

MODEL_PATH = (
    ROOT / "models" / "calibrated_scoring"
    / "aegie_calibrated_scoring.joblib"
)

TEST_FILES = [
    ROOT / "results" / "aegie_frozen_test_predictions.csv",
    ROOT / "results" / "aegie_frozen_test_metrics.csv",
    ROOT / "results" / "aegie_frozen_test_role_metrics.csv",
    ROOT / "results" / "aegie_frozen_test_metadata.json",
]

HUMAN_COLUMNS = [
    "relevance_score",
    "technical_score",
    "clarity_score",
    "communication_score",
    "overall_score",
    "annotator_id",
]

NUMERIC_FEATURES = [
    "whole_similarity",
    "sentence_mean_best_similarity",
    "sentence_max_best_similarity",
    "sentence_min_best_similarity",
    "concept_mean_best_similarity",
    "concept_max_best_similarity",
    "concept_min_best_similarity",
    "reference_sentence_count",
    "answer_sentence_count",
    "reference_concept_count",
    "duration_sec",
    "word_count",
    "wpm",
    "filler_count",
    "pause_count",
    "filler_rate_per_100_words",
    "pause_rate_per_minute",
]


def report(name, status, detail):
    print(f"\n{name}: {status}")
    print(f"  {detail}")


def main():

    print("=" * 65)
    print("AEGIE PHASE II - CALIBRATION READINESS REPORT")
    print("=" * 65)

    required_files = [
        DATASET_PATH,
        FEATURE_PATH,
        ANNOTATION_PATH,
    ]

    for path in required_files:
        if not path.exists():
            report(
                path.name,
                "BLOCKED",
                "Required file is missing."
            )
            return

    dataset = pd.read_csv(DATASET_PATH)
    features = pd.read_csv(FEATURE_PATH)
    annotations = pd.read_csv(ANNOTATION_PATH)

    # 1. Human reference labels
    missing_columns = [
        column for column in HUMAN_COLUMNS
        if column not in dataset.columns
    ]

    if missing_columns:
        report(
            "Human reference labels",
            "BLOCKED",
            f"Missing columns: {missing_columns}"
        )
    else:
        populated = dataset[HUMAN_COLUMNS].notna().sum()
        total = int(populated.sum())

        if total == 0:
            report(
                "Human reference labels",
                "NOT READY",
                "No genuine human ratings or annotator IDs found."
            )
        else:
            report(
                "Human reference labels",
                "REVIEW REQUIRED",
                f"Populated values: {total}. Inspect label completeness."
            )

    # 2. Evaluation feature quality
    missing_features = [
        column for column in NUMERIC_FEATURES
        if column not in features.columns
    ]

    if missing_features:
        report(
            "Evaluation features",
            "BLOCKED",
            f"Missing columns: {missing_features}"
        )
    else:
        numeric = features[NUMERIC_FEATURES].apply(
            pd.to_numeric,
            errors="coerce"
        )

        missing_values = int(numeric.isna().sum().sum())
        infinite_values = int(
            np.isinf(numeric.to_numpy()).sum()
        )

        if missing_values == 0 and infinite_values == 0:
            report(
                "Evaluation features",
                "PASS",
                f"{len(features)} records; all 17 features are finite."
            )
        else:
            report(
                "Evaluation features",
                "CHECK REQUIRED",
                f"Missing/non-numeric: {missing_values}; "
                f"Infinite: {infinite_values}."
            )

    # 3. Sample ID integrity
    dataset_ids = set(dataset["sample_id"].dropna())
    feature_ids = set(features["sample_id"].dropna())

    duplicates = int(features["sample_id"].duplicated().sum())

    report(
        "Sample ID alignment",
        "PASS" if duplicates == 0
        and feature_ids.issubset(dataset_ids)
        else "CHECK REQUIRED",
        f"Feature records: {len(features)}; "
        f"duplicate feature IDs: {duplicates}; "
        f"features without dataset rows: "
        f"{len(feature_ids - dataset_ids)}."
    )

    # 4. AI annotation integrity
    required_annotation_columns = [
        "sample_id",
        "annotation_source",
        "human_score",
        "calibrated_score",
    ]

    missing_annotation_columns = [
        column for column in required_annotation_columns
        if column not in annotations.columns
    ]

    if missing_annotation_columns:
        report(
            "AI annotation integrity",
            "BLOCKED",
            f"Missing columns: {missing_annotation_columns}"
        )
    else:
        sources = annotations["annotation_source"].dropna()
        ai_only = (
            len(sources) > 0
            and sources.eq("AI_GENERATED").all()
        )

        human_scores = annotations["human_score"].notna().sum()
        calibrated_scores = (
            annotations["calibrated_score"].notna().sum()
        )

        annotation_ids = set(
            annotations["sample_id"].dropna()
        )

        aligned = annotation_ids == feature_ids

        status = (
            "PASS"
            if ai_only and human_scores == 0
            and calibrated_scores == 0 and aligned
            else "CHECK REQUIRED"
        )

        report(
            "AI annotation integrity",
            status,
            f"Records: {len(annotations)}; "
            f"AI-only: {ai_only}; "
            f"human scores: {human_scores}; "
            f"calibrated scores: {calibrated_scores}; "
            f"sample alignment: {aligned}."
        )

    # 5. Participant distribution
    if "participant_id" in features.columns:
        participants = features["participant_id"].nunique()
        report(
            "Participant coverage",
            "INFORMATION",
            f"{participants} unique participants in development features."
        )

    # 6. Trained calibration model
    if MODEL_PATH.exists():
        report(
            "Calibration model",
            "FOUND",
            str(MODEL_PATH.relative_to(ROOT))
        )
    else:
        report(
            "Calibration model",
            "NOT READY",
            "No trained calibrated scoring model exists."
        )

    # 7. Frozen TEST evidence
    missing_test_files = [
        path.name for path in TEST_FILES
        if not path.exists()
    ]

    if missing_test_files:
        report(
            "Frozen TEST evidence",
            "NOT READY",
            f"Missing artifacts: {missing_test_files}"
        )
    else:
        report(
            "Frozen TEST evidence",
            "FILES FOUND",
            "All expected artifact files exist. "
            "Their contents still require verification."
        )

    print("\n" + "=" * 65)
    print("READINESS SUMMARY")
    print("=" * 65)
    print("AI-assisted annotation: implemented and stored separately.")
    print("Feature readiness: inspected by this diagnostic.")
    print("Human-score calibration: pending genuine human ratings.")
    print("Final research validation: pending frozen TEST evidence.")
    print("\nNo files were modified by this checker.")


if __name__ == "__main__":
    main()

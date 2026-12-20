
import pandas as pd

from src.agents.semantic_evaluator import prepare_semantic_evaluation
from src.agents.evaluation_features import build_evaluation_features
from src.evaluation_feature_store import save_evaluation_features


SAMPLE_ID = "AEGIE_P001_DS_E02_20260927_195316_306587"
DATASET_PATH = "data/development_dataset.csv"
FEATURE_PATH = "data/development_evaluation_features.csv"


def main():
    # 1. Verify the existing response row.
    dataset = pd.read_csv(DATASET_PATH)
    row_match = dataset[dataset["sample_id"] == SAMPLE_ID]

    assert len(row_match) == 1, (
        f"Expected exactly one response row; found {len(row_match)}"
    )

    row = row_match.iloc[0]

    assert isinstance(row["transcript"], str) and row["transcript"].strip(), (
        "Transcript is missing. Stopping."
    )

    # 2. Prevent duplicate feature records.
    features_df = pd.read_csv(FEATURE_PATH)

    assert not (features_df["sample_id"] == SAMPLE_ID).any(), (
        "Feature record already exists. No changes made."
    )

    # 3. Reconstruct the evaluation state from genuine stored data.
    state = {
        "participant_id": row["participant_id"],
        "job_role": row["job_role"],
        "current_question": {
            "question_id": row["question_id"],
            "question_text": row["question_text"],
            "difficulty": row["difficulty"],
        },
        "transcript": row["transcript"],
        "duration_sec": float(row["duration_sec"]),
        "word_count": int(row["word_count"]),
        "wpm": float(row["wpm"]),
        "filler_count": int(row["filler_count"]),
        "pause_count": int(row["pause_count"]),
    }

    # 4. Generate semantic evidence using the existing evaluators.
    semantic_result = prepare_semantic_evaluation(
        state,
        generate_semantic_evidence=True,
    )

    if not semantic_result.get("ready"):
        raise RuntimeError(
            f"Semantic evaluation failed: {semantic_result}"
        )

    state["evaluation_context"] = semantic_result.get(
        "evaluation_context"
    )
    state["semantic_evidence"] = semantic_result.get(
        "semantic_evidence"
    )
    state["evaluation_model"] = semantic_result.get(
        "evaluation_model"
    )

    assert isinstance(state["semantic_evidence"], dict), (
        "Semantic evidence is missing or invalid."
    )

    # 5. Build the evaluation features.
    feature_result = build_evaluation_features(state)

    if not feature_result.get("success"):
        raise RuntimeError(
            f"Feature generation failed: {feature_result}"
        )

    evaluation_features = feature_result.get("features")

    assert isinstance(evaluation_features, dict), (
        f"Feature dictionary missing: {feature_result}"
    )

    # 6. Save through the existing protected feature store.
    save_result = save_evaluation_features(
        sample_id=SAMPLE_ID,
        collection_mode="DEVELOPMENT",
        features=evaluation_features,
    )

    print("\nFEATURE STORE RESULT:")
    print(save_result)

    if not save_result.get("success"):
        raise RuntimeError("Feature record was not saved successfully.")

    # 7. Verify the saved record.
    verified = pd.read_csv(FEATURE_PATH)
    saved_match = verified[verified["sample_id"] == SAMPLE_ID]

    assert len(saved_match) == 1, (
        f"Expected one saved feature record; found {len(saved_match)}"
    )

    print("\nRECOVERY VERIFIED")
    print("Feature records:", len(verified))
    print("Target sample records:", len(saved_match))
    print(saved_match.to_string(index=False))


if __name__ == "__main__":
    main()

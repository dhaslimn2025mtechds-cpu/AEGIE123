
import pandas as pd

from src.ai_annotation import AIAnnotationManager
from src.annotation_store import AnnotationStore


SAMPLE_ID = "AEGIE_P001_DS_E02_20260927_195316_306587"
DATASET_PATH = "data/development_dataset.csv"
ANNOTATION_PATH = "data/ai_annotations_v2.csv"


def main():
    # 1. Verify the existing response.
    dataset = pd.read_csv(DATASET_PATH)
    matched = dataset[dataset["sample_id"] == SAMPLE_ID]

    assert len(matched) == 1, (
        f"Expected one response row, found {len(matched)}"
    )

    row = matched.iloc[0]
    transcript = row["transcript"]

    assert isinstance(transcript, str) and transcript.strip(), (
        "Transcript is missing."
    )

    # 2. Verify the existing annotation file.
    annotations_df = pd.read_csv(ANNOTATION_PATH)

    assert not (annotations_df["sample_id"] == SAMPLE_ID).any(), (
        "Target annotations already exist. Stopping."
    )

    # 3. Generate AI-assisted concept annotations.
    manager = AIAnnotationManager()

    annotation = manager.annotate_response(
        sample_id=SAMPLE_ID,
        question_id=str(row["question_id"]),
        transcript=transcript,
    )

    if not annotation.get("success"):
        raise RuntimeError(
            f"Annotation generation failed: {annotation}"
        )

    assert annotation["annotation_source"] == "AI_GENERATED"
    assert annotation["human_score"] is None
    assert annotation["calibrated_score"] is None

    print("Generated concept annotations:",
          len(annotation["concept_annotations"]))
    print("Human review status:",
          annotation["human_review_status"])

    # 4. Save to the existing v2 annotation dataset.
    store = AnnotationStore(file_path=ANNOTATION_PATH)

    save_result = store.save_annotation(annotation)

    print("\nANNOTATION STORE RESULT:")
    print(save_result)

    if not save_result.get("success"):
        raise RuntimeError(
            f"Annotation storage failed: {save_result}"
        )

    # 5. Verify the saved records.
    verified = pd.read_csv(ANNOTATION_PATH)
    target = verified[verified["sample_id"] == SAMPLE_ID]

    assert len(target) == len(annotation["concept_annotations"])
    assert target["annotation_source"].eq("AI_GENERATED").all()
    assert target["human_review_status"].eq("PENDING").all()
    assert target["human_score"].isna().all()
    assert target["calibrated_score"].isna().all()

    print("\nANNOTATION RECOVERY VERIFIED")
    print("Total annotation records:", len(verified))
    print("Recovered concept records:", len(target))
    print("Target sample:", SAMPLE_ID)
    print("\nRecovered annotations:")
    print(
        target[
            [
                "concept_number",
                "expected_concept",
                "annotation_label",
                "similarity_evidence",
                "human_review_status",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()

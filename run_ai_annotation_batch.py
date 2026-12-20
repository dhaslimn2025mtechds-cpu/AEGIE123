
import pandas as pd

from src.ai_annotation import AIAnnotationManager
from src.annotation_store import AnnotationStore


# 1. Load answered interview responses
dataset = pd.read_csv("data/development_dataset.csv")

dataset = dataset.dropna(subset=["transcript"])

dataset = dataset[
    dataset["transcript"].astype(str).str.strip() != ""
]

print("Answered responses:", len(dataset))


# 2. Initialize annotation manager and separate storage
manager = AIAnnotationManager()

store = AnnotationStore(
    file_path="data/ai_annotations_v2.csv"
)


# 3. Process each response
successful = 0
failed = 0

for index, row in dataset.iterrows():

    print(
        f"Processing {index + 1}/{len(dataset)}:",
        row["question_id"]
    )

    try:

        annotation = manager.annotate_response(
            sample_id=row["sample_id"],
            question_id=row["question_id"],
            transcript=row["transcript"]
        )

        if annotation.get("success"):

            result = store.save_annotation(annotation)

            if result.get("success"):
                successful += 1
            else:
                failed += 1
                print("Storage issue:", result["status"])

        else:
            failed += 1
            print("Annotation issue:", annotation["status"])

    except Exception as error:

        failed += 1
        print("Error:", str(error))


# 4. Display summary
print("\n========== BATCH ANNOTATION SUMMARY ==========")
print("Responses processed:", len(dataset))
print("Successfully saved:", successful)
print("Failed:", failed)
print("Output file: data/ai_annotations_v2.csv")
print("==============================================")

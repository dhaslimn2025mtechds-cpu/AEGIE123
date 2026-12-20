"""
AEGIE Phase II - AI Annotation Storage

Stores AI-generated concept annotations separately
from human evaluation labels and calibrated scores.
"""

import csv
import os
import tempfile
import threading

class AnnotationStore:

    COLUMNS = [
        "sample_id",
        "question_id",
        "concept_number",
        "expected_concept",
        "supporting_sentence",
        "supporting_sentence_number",
        "similarity_evidence",
        "annotation_label",
        "explanation",
        "annotation_source",
        "annotation_model",
        "annotation_timestamp_utc",
        "human_review_status",
        "human_score",
        "calibrated_score"
    ]

    def __init__(self, file_path="data/ai_annotations.csv"):
        self.file_path = file_path
        self.lock = threading.Lock()

        os.makedirs(
            os.path.dirname(self.file_path) or ".",
            exist_ok=True
        )

        self._initialize_file()

    def _initialize_file(self):

        with self.lock:

            if not os.path.exists(self.file_path):
                self._write_records([])

            else:
                with open(
                    self.file_path,
                    "r",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    reader = csv.DictReader(file)

                    if reader.fieldnames != self.COLUMNS:
                        raise ValueError(
                            "Annotation CSV schema mismatch. "
                            "Existing file was not modified."
                        )

    def _write_records(self, records):

        directory = os.path.dirname(
            self.file_path
        ) or "."

        file_descriptor, temp_path = tempfile.mkstemp(
            prefix=".ai_annotations_",
            suffix=".tmp",
            dir=directory,
            text=True
        )

        try:

            with os.fdopen(
                file_descriptor,
                "w",
                newline="",
                encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=self.COLUMNS
                )

                writer.writeheader()

                writer.writerows(records)

            os.replace(
                temp_path,
                self.file_path
            )

        except Exception:

            if os.path.exists(temp_path):
                os.remove(temp_path)

            raise

    def save_annotation(self, annotation):

        if not annotation.get("success"):
            return {
                "success": False,
                "status": "INVALID_ANNOTATION"
            }

        if annotation.get("annotation_source") != "AI_GENERATED":
            return {
                "success": False,
                "status": "INVALID_ANNOTATION_SOURCE"
            }

        sample_id = annotation.get("sample_id")

        if not sample_id:
            return {
                "success": False,
                "status": "SAMPLE_ID_MISSING"
            }

        concept_annotations = annotation.get(
            "concept_annotations",
            []
        )

        if not concept_annotations:
            return {
                "success": False,
                "status": "CONCEPT_ANNOTATIONS_MISSING"
            }

        with self.lock:

            records = []

            if os.path.exists(self.file_path):

                with open(
                    self.file_path,
                    "r",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    records = list(
                        csv.DictReader(file)
                    )

            existing_ids = {
                (
                    str(row["sample_id"]),
                    str(row["concept_number"])
                )
                for row in records
            }

            new_records = []

            for item in concept_annotations:

                key = (
                    str(sample_id),
                    str(item["concept_number"])
                )

                if key in existing_ids:
                    return {
                        "success": False,
                        "status": "ANNOTATION_ALREADY_EXISTS"
                    }

                # Register the key immediately.
                # This prevents duplicates within
                # the same incoming annotation batch.
                existing_ids.add(key)

                new_records.append({
                    "sample_id": sample_id,
                    "question_id": annotation["question_id"],
                    "concept_number": item["concept_number"],
                    "expected_concept": item["expected_concept"],
                    "supporting_sentence": item["supporting_sentence"],
                    "supporting_sentence_number": (
                        item["supporting_sentence_number"]
                    ),
                    "similarity_evidence": (
                        item["similarity_evidence"]
                    ),
                    "annotation_label": item["annotation_label"],
                    "explanation": item["explanation"],
                    "annotation_source": "AI_GENERATED",
                    "annotation_model": annotation["annotation_model"],
                    "annotation_timestamp_utc": (
                        annotation["annotation_timestamp_utc"]
                    ),
                    "human_review_status": "PENDING",
                    "human_score": "",
                    "calibrated_score": ""
                })

            records.extend(new_records)

            self._write_records(records)

        return {
            "success": True,
            "status": "ANNOTATION_SAVED",
            "sample_id": sample_id,
            "concept_records_saved": len(new_records),
            "file_path": self.file_path
        }
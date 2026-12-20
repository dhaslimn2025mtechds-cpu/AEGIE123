"""
AEGIE Phase II - AI Reference Rating Storage

Stores LLM-generated reference ratings separately from:
- Human annotations
- AI-generated concept annotations
- AEGIE system evaluation predictions

IMPORTANT:
AI reference ratings are pseudo-labels, not human-validated
ground truth or independent evidence of recruitment accuracy.
"""

import csv
import os
import tempfile
import threading
import uuid

from datetime import datetime, timezone


class AIReferenceRatingStore:

    COLUMNS = [
        "rating_id",
        "sample_id",
        "question_id",
        "job_role",
        "annotation_source",
        "model_name",
        "prompt_version",
        "rubric_version",
        "relevance_score",
        "technical_score",
        "clarity_score",
        "communication_score",
        "overall_score",
        "score_justification",
        "rating_timestamp_utc"
    ]

    SCORE_FIELDS = [
        "relevance_score",
        "technical_score",
        "clarity_score",
        "communication_score",
        "overall_score"
    ]

    def __init__(
        self,
        file_path="data/ai_reference_ratings.csv"
    ):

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
                            "AI reference rating CSV schema mismatch. "
                            "Existing file was not modified."
                        )

    def _write_records(self, records):

        directory = (
            os.path.dirname(self.file_path) or "."
        )

        file_descriptor, temp_path = tempfile.mkstemp(
            prefix=".ai_reference_ratings_",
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

    def save_rating(self, rating):

        if not isinstance(rating, dict):

            return {
                "success": False,
                "status": "INVALID_RATING"
            }

        # Validate sample identifier.

        sample_id = rating.get("sample_id")

        if (
            not isinstance(sample_id, str)
            or not sample_id.strip()
        ):

            return {
                "success": False,
                "status": "SAMPLE_ID_MISSING"
            }

        # Validate required metadata.

        metadata_fields = [
            "question_id",
            "job_role",
            "model_name",
            "prompt_version",
            "rubric_version"
        ]

        for field in metadata_fields:

            value = rating.get(field)

            if (
                not isinstance(value, str)
                or not value.strip()
            ):

                return {
                    "success": False,
                    "status": "INVALID_METADATA",
                    "field": field
                }

        # Enforce explicit AI-reference provenance.

        if rating.get("annotation_source") != "AI_REFERENCE":

            return {
                "success": False,
                "status": "INVALID_ANNOTATION_SOURCE"
            }

        # Validate all five scoring dimensions.

        for field in self.SCORE_FIELDS:

            value = rating.get(field)

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 1 <= value <= 5
            ):

                return {
                    "success": False,
                    "status": "INVALID_SCORE",
                    "field": field
                }

        # Validate justification.

        justification = rating.get(
            "score_justification"
        )

        if (
            not isinstance(justification, str)
            or not justification.strip()
        ):

            return {
                "success": False,
                "status": "INVALID_JUSTIFICATION"
            }

        sample_id = sample_id.strip()

        new_record = {
            "rating_id": str(uuid.uuid4()),
            "sample_id": sample_id,
            "question_id": rating["question_id"].strip(),
            "job_role": rating["job_role"].strip(),
            "annotation_source": "AI_REFERENCE",
            "model_name": rating["model_name"].strip(),
            "prompt_version": rating["prompt_version"].strip(),
            "rubric_version": rating["rubric_version"].strip(),

            **{
                field: rating[field]
                for field in self.SCORE_FIELDS
            },

            "score_justification": justification.strip(),

            "rating_timestamp_utc": datetime.now(
                timezone.utc
            ).isoformat()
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

            # Prevent duplicate ratings generated with
            # the same model, prompt and rubric versions.

            for row in records:

                if (
                    row["sample_id"] == sample_id
                    and row["model_name"] == new_record["model_name"]
                    and row["prompt_version"] == new_record["prompt_version"]
                    and row["rubric_version"] == new_record["rubric_version"]
                ):

                    return {
                        "success": False,
                        "status": "DUPLICATE_AI_REFERENCE_RATING"
                    }

            records.append(new_record)

            self._write_records(records)

        return {
            "success": True,
            "status": "AI_REFERENCE_RATING_SAVED",
            "sample_id": sample_id,
            "rating_id": new_record["rating_id"],
            "annotation_source": "AI_REFERENCE",
            "file_path": self.file_path
        }

    def get_ratings(self, sample_id=None):

        with self.lock:

            if not os.path.exists(self.file_path):
                return []

            with open(
                self.file_path,
                "r",
                newline="",
                encoding="utf-8"
            ) as file:

                records = list(
                    csv.DictReader(file)
                )

        if sample_id is not None:

            records = [
                row
                for row in records
                if row["sample_id"] == str(sample_id)
            ]

        return records

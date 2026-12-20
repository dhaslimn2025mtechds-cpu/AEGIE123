
"""
AEGIE Phase II - AI-Assisted Annotation Module

Purpose:
1. Retrieve the expected concepts for an interview question.
2. Identify the closest answer sentence for each concept.
3. Store semantic similarity as supporting evidence.
4. Keep AI annotations separate from human scores.

Research integrity:
- Semantic similarity does not prove technical correctness.
- Every concept requires review.
- No human scores are generated.
- No calibrated scores are generated.
"""

from datetime import datetime, timezone

try:
    from .agents.sentence_concept_evaluator import (
        SentenceConceptEvaluator
    )
except ImportError:
    from agents.sentence_concept_evaluator import (
        SentenceConceptEvaluator
    )


class AIAnnotationManager:

    def __init__(self):
        self.evaluator = SentenceConceptEvaluator()

    @staticmethod
    def _annotate_concept(concept, sentence, similarity):

        sentence = str(sentence or "").strip()
        concept = str(concept or "").strip()

        if not sentence:
            label = "NO_CLEAR_MATCH"
            explanation = (
                "No supporting answer sentence was identified."
            )
        else:
            label = "REQUIRES_REVIEW"
            explanation = (
                "This is the sentence with the highest semantic "
                "similarity to the expected concept. Similarity "
                "does not establish whether the explanation is "
                "technically correct or complete. Human review "
                "is required."
            )

        return {
            "annotation_label": label,
            "explanation": explanation,
            "similarity_evidence": round(
                float(similarity), 4
            )
        }

    def annotate_response(
        self,
        sample_id,
        question_id,
        transcript
    ):

        if not sample_id:
            raise ValueError("sample_id is required.")

        if not question_id:
            raise ValueError("question_id is required.")

        if transcript is None or not str(transcript).strip():
            raise ValueError(
                "A non-empty transcript is required."
            )

        evidence = self.evaluator.evaluate(
            question_id,
            transcript
        )

        if not evidence.get("success"):
            return {
                "success": False,
                "status": evidence.get(
                    "status",
                    "ANNOTATION_EVIDENCE_UNAVAILABLE"
                ),
                "sample_id": sample_id,
                "question_id": question_id
            }

        annotations = []

        for item in evidence.get("concept_results", []):

            concept_annotation = self._annotate_concept(
                item["concept"],
                item["best_sentence"],
                item["best_similarity"]
            )

            annotations.append({
                "concept_number": item["concept_number"],
                "expected_concept": item["concept"],
                "supporting_sentence": item["best_sentence"],
                "supporting_sentence_number": (
                    item["best_sentence_number"]
                ),
                **concept_annotation
            })

        return {
            "success": True,
            "status": "AI_ANNOTATION_COMPLETED",
            "sample_id": sample_id,
            "question_id": question_id,
            "annotation_source": "AI_GENERATED",
            "annotation_model": (
                "MINILM_ONNX_SEMANTIC_EVIDENCE"
            ),
            "annotation_timestamp_utc": (
                datetime.now(timezone.utc).isoformat()
            ),
            "concept_annotations": annotations,
            "concepts_requiring_review": sum(
                item["annotation_label"] == "REQUIRES_REVIEW"
                for item in annotations
            ),
            "technical_correctness_status": "REQUIRES_REVIEW",
            "human_review_status": "PENDING",
            "human_score": None,
            "calibrated_score": None
        }

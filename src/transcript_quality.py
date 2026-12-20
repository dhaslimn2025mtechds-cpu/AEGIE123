"""
AEGIE transcript-quality screening.

Heuristic warnings for manual audio review only.
This module does not estimate ASR confidence, alter transcripts, or change scores.
"""

import re


def assess_transcript_quality(transcript, audio_duration_seconds=None):
    warnings = []

    if transcript is None:
        return {
            "review_required": True,
            "quality_status": "TRANSCRIPT_MISSING",
            "warnings": ["Transcript is unavailable."],
            "word_count": 0,
            "words_per_second": None,
        }

    original = str(transcript)
    cleaned = original.strip()

    if not cleaned:
        warnings.append("Transcript is empty.")

    words = re.findall(r"\b[\w']+\b", cleaned.lower())
    word_count = len(words)

    if 0 < word_count < 4:
        warnings.append("Transcript contains fewer than four words.")

    if word_count >= 6:
        repeated_words = sum(
            words[index] == words[index - 1]
            for index in range(1, word_count)
        )
        if repeated_words >= 3:
            warnings.append("Multiple consecutive repeated words detected.")

        trigrams = [
            tuple(words[index:index + 3])
            for index in range(word_count - 2)
        ]
        if len(trigrams) != len(set(trigrams)):
            warnings.append("Repeated three-word phrases detected.")

    unusual_chars = re.findall(r"[^\w\s.,!?;:'\"()\-/]", cleaned)
    if len(unusual_chars) >= 3:
        warnings.append("Multiple unusual characters detected.")

    words_per_second = None
    if audio_duration_seconds is not None:
        try:
            duration = float(audio_duration_seconds)
            if duration > 0:
                words_per_second = word_count / duration
        except (TypeError, ValueError):
            warnings.append("Audio duration is invalid; word-rate check skipped.")

    review_required = bool(warnings)
    return {
        "review_required": review_required,
        "quality_status": (
            "REVIEW_REQUIRED" if review_required
            else "NO_HEURISTIC_WARNING"
        ),
        "warnings": warnings,
        "word_count": word_count,
        "words_per_second": words_per_second,
    }

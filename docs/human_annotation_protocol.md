# AEGIE Phase II — Human Annotation Protocol

## 1. Purpose

This protocol defines how human reviewers should evaluate interview answers in AEGIE Phase II.

The purpose is to establish a consistent human-rating procedure for comparing human evaluations with AEGIE-generated evaluation scores.

Human ratings must be based on the candidate's actual answer and the expected concepts for the interview question.

AI-generated annotations must not be treated as verified human ratings.

## 2. Scoring Scale

All five evaluation dimensions use a common five-point scale.

| Score | Rating | General meaning |
|---|---|---|
| 1 | Very Poor | Major deficiencies |
| 2 | Poor | Significant deficiencies |
| 3 | Average | Partially satisfactory |
| 4 | Good | Mostly satisfactory |
| 5 | Excellent | Fully satisfactory |

Reviewers must assign scores based on the dimension-specific criteria below.

## 3. Evaluation Dimensions

### 3.1 Relevance

Measures how closely the answer addresses the interview question.

- 1 — Answer is unrelated to the question.
- 2 — Answer has very limited connection to the question.
- 3 — Answer addresses the main topic but includes irrelevant information or omissions.
- 4 — Answer is relevant with only minor deviations.
- 5 — Answer directly and completely addresses the question.

### 3.2 Technical Correctness

Measures the accuracy of technical concepts, explanations and terminology.

- 1 — Major technical errors or fundamentally incorrect explanation.
- 2 — Several technical errors and weak understanding.
- 3 — Partially correct explanation with some errors or missing concepts.
- 4 — Technically correct with minor omissions.
- 5 — Accurate explanation demonstrating strong technical understanding.

### 3.3 Concept Coverage (Supporting Criterion)

Concept coverage is considered when assessing technical correctness and answer completeness.

It measures how many important expected concepts are demonstrated in the answer.

Reviewers should consider:

- 1 — Almost none of the expected concepts are demonstrated.
- 2 — Only a small portion of expected concepts is demonstrated.
- 3 — Some important concepts are demonstrated, but several are missing.
- 4 — Most expected concepts are demonstrated.
- 5 — All or nearly all important expected concepts are demonstrated.

Important: Concept coverage is a supporting assessment criterion, not an independent human scoring field in the current AEGIE dataset.

### 3.4 Clarity

Measures how understandable and logically structured the explanation is.

- 1 — Explanation is extremely difficult to understand.
- 2 — Explanation is poorly structured and frequently unclear.
- 3 — Main idea is understandable, but some parts are confusing.
- 4 — Explanation is clear and logically organised.
- 5 — Explanation is exceptionally clear and well structured.

### 3.5 Communication

Measures how effectively the candidate expresses the answer verbally.

Consider:
- Fluency
- Appropriate speaking pace
- Pronunciation and intelligibility
- Unnecessary pauses and filler words
- Ability to communicate ideas effectively

Scoring:

- 1 — Communication is extremely difficult to follow.
- 2 — Frequent communication difficulties affect understanding.
- 3 — Communication is understandable but inconsistent.
- 4 — Communication is effective with minor issues.
- 5 — Communication is fluent, effective and consistently understandable.

## 4. Distinguishing Clarity and Communication

Clarity and communication must be evaluated separately.

**Clarity** concerns the organisation and understandability of the explanation itself.

**Communication** concerns the candidate's verbal delivery.

Example:

A candidate may provide a technically correct and logically organised answer but speak with frequent interruptions. The answer may receive a high clarity score and a lower communication score.

Reviewers must avoid assigning the same score automatically to both dimensions.

## 5. Overall Score

The overall score represents the reviewer's holistic assessment of the answer.

Reviewers should consider:

- Relevance to the question.
- Technical correctness.
- Coverage of expected concepts.
- Clarity of explanation.
- Effectiveness of verbal communication.

The overall score must reflect the quality of the complete response.

It should not be assigned automatically based only on one dimension.

Reviewers must not change individual dimension scores merely to make them match the overall score.

## 6. Special Cases

### Incomplete Answers

Evaluate only the information actually provided.

Do not assume that the candidate knows concepts that were not demonstrated.

### Irrelevant Answers

Assign a low relevance score. Technical correctness should still be assessed independently when the answer contains identifiable technical claims.

### Technically Incorrect Answers

Penalise technical correctness according to the seriousness of the errors.

Do not award high technical scores merely because the answer contains relevant terminology.

### Short Answers

A short answer is not automatically a poor answer.

Evaluate whether it sufficiently addresses the question and demonstrates the expected concepts.

### Unclear Audio

If the recording is not sufficiently understandable, mark it as requiring review rather than guessing the candidate's intended answer.

## 7. Independent Human Review

Each response should preferably be evaluated independently by two human reviewers.

Reviewers must:

1. Read the interview question and its expected concepts.
2. Review the candidate's answer or verified transcript.
3. Assign scores independently for all five dimensions.
4. Record a short justification for each score.
5. Avoid viewing another reviewer's scores before submitting their own ratings.

Independent scoring helps reduce reviewer influence and supports the assessment of inter-rater agreement.

## 8. Disagreement Resolution

After independent reviews, compare the scores.

If reviewers assign different scores:

1. Record both original scores.
2. Identify the dimension where disagreement occurred.
3. Review the answer and scoring criteria again.
4. Discuss the reason for the disagreement.
5. Record an agreed score where consensus is reached.
6. If consensus is not possible, refer the response to a third reviewer.

Original independent ratings must be preserved. Consensus scores must be stored separately.

## 9. Annotation Records

Each human review should contain:

- sample_id
- annotator_id
- review_id
- relevance_score
- technical_score
- clarity_score
- communication_score
- overall_score
- score_justification
- review_status
- review_timestamp

Each score must be an integer between 1 and 5.

Annotator IDs should be unique and should not contain unnecessary personal information.

## 10. Human and AI Annotation Separation

Human ratings and AI-generated annotations must be stored separately.

AI-generated annotations must retain their source identification and review status.

Human scores must only be recorded after an actual human reviewer has evaluated the response.

Do not convert AI-generated scores or similarity values into human ratings.

Do not overwrite original AI annotations when recording human evaluations.

## 11. Inter-Rater Reliability

When genuine independent human ratings have been collected, inter-rater reliability should be measured.

Recommended measures:

- Cohen's Kappa for two reviewers using categorical agreement.
- Weighted Cohen's Kappa for ordinal five-point ratings.
- Intraclass Correlation Coefficient (ICC) where appropriate for numerical rating agreement.

Reliability should be calculated separately for each scoring dimension.

The selected statistic, calculation method and number of reviewed samples must be documented.

No reliability result should be reported before genuine independent human ratings are available.

## 12. Research Integrity

The following rules must be followed:

1. Never fabricate human ratings.
2. Never label AI-generated annotations as human annotations.
3. Preserve original independent reviewer scores.
4. Record disagreements instead of silently removing them.
5. Maintain traceability through sample IDs and annotator IDs.
6. Report missing human evaluations transparently.
7. Do not claim human–AI calibration until genuine human ratings have been collected and calibration has been performed.

## 13. Current Phase II Status

The AEGIE Phase II implementation includes an AI-assisted annotation workflow and evaluation feature storage.

The human annotation protocol is documented separately.

Genuine human annotation collection, inter-rater reliability assessment and human–AI calibration remain pending.

Final research validation must be reported only after the required human-rating and frozen test evidence has been obtained.

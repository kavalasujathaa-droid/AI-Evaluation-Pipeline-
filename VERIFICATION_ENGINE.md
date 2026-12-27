# Verification Engine Specification (v2.0.0)

**Module:** `evaluation/verification.py` + `evaluation/reference_validator.py`  
**Evaluator Version:** `2.0.0`  
**Design Principle:** Never fabricate correctness, confidence percentages, citations, or evidence. Multi-model agreement is ALWAYS separated from factual correctness.

---

## 1. Pipeline Overview

```text
QUESTION CLASSIFICATION
   -> INDEPENDENT MODEL RESPONSES (sequential; no cross-model leakage)
   -> INDEPENDENT VERIFICATION (math AST / document evidence / static code AST / reference)
   -> OPTIONAL ANONYMIZED AI JUDGE (explicit opt-in; different model preferred)
   -> MULTI-MODEL AGREEMENT ANALYSIS (separate from truth)
   -> EXPLAINABLE RESULT + EVIDENCE + HONEST LIMITATIONS
```

## 2. Supported Verification Methods

| Task Type | Method | Needs Expected Answer? | How It Works | Honest Limitation |
| :--- | :--- | :--- | :--- | :--- |
| Arithmetic (`23 + 65`) | `math_ast` | **No** | Safe Python `ast` allowlist (`+`, `-`, `*`, `/`, unary `+/-`, parens; max len 120, max 40 nodes, max `1e12`). Never uses `eval()` or `exec()`. | Rejects algebraic equations and date strings. |
| Percentages (`20% of 150`, `50 is what % of 200`, `increase/decrease X by Y%`) | `math_ast` | **No** | Regex pattern extraction + exact arithmetic computation. | Compound multi-step word problems fall back to `Unverified`. |
| Fractions (`1/2 + 1/3`) | `math_ast` | **No** | Exact rational calculation via `fractions.Fraction`. | Only integer-ratio expressions without decimals. |
| User-provided reference | `reference_match` | Yes | Normalizes case/punctuation, accepts `accepted_answers`, flags math reference conflicts as `Reference Mismatch`. | Distinguishes `Matches Provided Reference` from independently verified truth. |
| Document-grounded QA | `document_evidence` | **No** | Local token-overlap passage retrieval + polarity/numeric conflict checks. Cites `source_name`, `heading`, `location`. | Confirms consistency with the supplied document, not external real-world truth. |
| Programming | `static_code` | **No** | Safe `ast.parse()` syntax check + requested function-name check. Never executes AI-generated code on host OS. | Runtime correctness is explicitly labeled **`Unverified`**. |
| Open-ended / optional judge | `ai_judge` | **No** | Anonymized (`Response A`, `Response B`) strict-JSON 1–5 rubric on relevance, completeness, instruction following, consistency, evidence agreement, clarity, unsupported claims. | Marked **`AI-Assessed`**, never `Verified Correct`; discloses self-judging if same model. |
| Unverifiable factual QA | `none` | **No** | Honest **`Unverified`** status with zero invented citations or scores. | Requires external document/reference for verification. |

## 3. Verification Status System

| Status | Meaning |
| :--- | :--- |
| **Verified Correct** | Matches independently established deterministic calculation. |
| **Verified Incorrect** | Contradicts independently verified calculation or fails static syntax AST check. |
| **Partial Match** | Mentioned correct value before ending on wrong value, missing requested function name, or partial overlap. |
| **Matches Provided Reference** | Matches a user-supplied reference answer (not independently fact-checked). |
| **Reference Mismatch** | User-supplied reference conflicts with independent math calculation; model is NOT penalized. |
| **Evidence Supported** | Supported by cited passage(s) from an uploaded document. |
| **Evidence Conflict** | Conflicts numerically or in negation polarity with cited document passage(s). |
| **AI-Assessed** | Scored by an optional anonymized AI Judge (AI-assisted judgment, not proven fact). |
| **Unverified** | No deterministic calculator, reference answer, or supporting document could verify correctness. |
| **Request Failed** | Provider error (timeout, quota, auth, network, thinking-token truncation); excluded from correctness. |

## 4. Multi-Model Agreement Rules

- Groups answers across 2+ models by normalized text or unique final numeric value.
- Extracts shared terms, unique terms, and possible contradictory negation phrasing.
- **When all models agree without independent verification:** displays `"Models agree — correctness not independently verified."` (UI uses plain hyphen).
- Never computes a fabricated majority-vote accuracy or confidence percentage.

## 5. Prompt-Injection & Host Safety Guarantees

- Uploaded DOCX/TXT/MD text is wrapped in `<evidence>` / `<evidence_data>` delimiters and explicitly treated strictly as untrusted data.
- DOCX parser enforces `PK\x03\x04` signature, `5 MB` compressed limit, `25 MB` uncompressed limit, `500` ZIP entries, rejects `.docm` / `vbaProject.bin`, encrypted files, and never fetches external relationships.
- No arbitrary user or model-generated code is ever passed to `eval()`, `exec()`, or subprocess execution.

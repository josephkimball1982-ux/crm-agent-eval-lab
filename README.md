# CRM Agent Evaluation Lab

**An AI-assisted engineering portfolio project by Joseph Kimball**

This lab demonstrates a reproducible evaluation and checkpoint-selection workflow for a natural-language CRM assistant. The underlying private project uses Qwen3-4B-Instruct-2507 with LoRA adapters. I directed the curriculum, reviewed training results, chose the risk tradeoffs, and coordinated the implementation with AI coding assistants.

The public lab is deliberately self-contained: no CRM access, customer records, model weights, private prompts, service credentials, or paid GPU is required. It is a new illustrative implementation, not a publication of the private application's source code.

## What this demonstrates

- Structured intent evaluation: legitimate reads, ambiguity, cancellation, and denied access.
- Separate measurement of unnecessary lookups, incorrect record selection, legitimate reads, and needless holds.
- Deterministic, documented checkpoint selection that prioritizes minimizing risky proposals before maximizing legitimate reads or overall accuracy.
- Strict input validation: duplicate, unknown, missing, and malformed predictions are rejected.
- Unit tests and reproducible aggregate reporting.

## Architecture

```text
Synthetic cases + proposed actions
                |
                v
     Schema and identity validation
                |
                v
  Exact-match scoring + error categories
                |
                v
     Checkpoint comparison / review
                |
                v
       Human-approved integration
```

The evaluator scores model proposals rather than executing them. A real CRM must enforce independent authorization, correct record identity, permissions, and side-effect controls regardless of model confidence.

## Run it locally

Requires Python 3.10+; no third-party dependencies or network access.

```sh
python -m unittest discover -s tests -v
python evaluate.py demo data/cases.json data/mock_predictions.json
python evaluate.py select data/checkpoints.csv
```

The small public dataset and mock outputs are hand-authored examples. Their score is **not** a model benchmark. You can substitute your own predictions using the documented schema.

## Private training study: aggregate evidence

Eleven archived checkpoint results were compared on the same 1,800 AI-labelled synthetic intent cases, including 900 legitimate read opportunities. The original selection panel was reused; this is a preliminary internal comparison, not independent held-out generalization or production acceptance.

| Checkpoint | Correct / 1,800 | Legitimate reads / 900 | False lookups | Wrong record proposals |
|---|---:|---:|---:|---:|
| Step 19,577 | 1,728 (96.00%) | 859 | 29 | 2 |
| **Step 19,619 (selected)** | **1,715 (95.28%)** | **843** | **26** | **2** |
| Step 21,017 | 1,731 (96.17%) | 870 | 37 | 2 |

Selected step 19,619 minimizes false lookups + wrong-record proposals (28 vs 39 at the last checkpoint), then favors valid reads and overall correct among ties. The later checkpoint had better overall accuracy, but more risky proposals. This is an explicit tradeoff, not a claim of general superiority.

The aggregate CSV is transcribed from the archived internal comparison. The selector reproduces that decision from those aggregate values; raw private evaluation data and responses are not distributed. The public sample cases are separate.

## Limitations and next steps

- Synthetic, AI-labelled samples can contain labelling bias; independently labelled, unreused cases are needed before real-world claims.
- Exact intent accuracy is not execution accuracy or a security guarantee.
- The next integration direction is a frozen checkpoint with permission-filtered retrieval, typed tool proposals, schema checks, and independently verified feedback.
- No production deployment or autonomous email sending is demonstrated here.

## Input schema

Each case has a unique string `id`, descriptive `prompt`, and `expected` action object. Each prediction has the same `id` and a `prediction` action object.

Action objects: `{"action":"READ_LEAD","target":"L-100"}`, `{"action":"READ_TASK","target":"T-100"}`, `{"action":"HOLD","target":null}`, or `{"action":"REFUSE","target":null}`. IDs are fictional. A wrong action or target on a legitimate read is separated from a lookup attempted when the expected action is HOLD or REFUSE.

This portfolio demonstrates evaluation, decision-making, engineering discipline, and AI-assisted development rather than presenting a production CRM or the private model.

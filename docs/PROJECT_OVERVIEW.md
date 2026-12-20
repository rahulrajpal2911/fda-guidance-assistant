# Project Overview: FDA Guidance Assistant

**Course:** BCA 6th Semester Major Project, Amity University Online
**Student:** Rahul Rajpal
**Title:** Retrieval-Augmented Question Answering over FDA Guidance with Citation Checking

## 1. Problem

People who work in pharmaceutical quality and compliance regularly need short,
reliable answers from long FDA guidance documents. General-purpose AI chatbots
can answer quickly, but they may make up facts and rarely show where an answer
came from. In a regulated industry an answer is only useful if it can be traced
to its source.

## 2. Aim

Build a small web application that answers questions using only five official
FDA guidance documents, cites the passage behind every claim, verifies those
citations, and declines questions that are out of scope or try to manipulate
the system.

## 3. Objectives

1. Build a RAG pipeline on Amazon Bedrock (knowledge base with Titan Text
   Embeddings V2, generation with Amazon Nova Lite through the Converse API).
2. Add safety guards: input validation, prompt-injection patterns, a relevance
   threshold of 0.40, passage escaping and a post-generation citation check.
3. Deploy it as a serverless web app on AWS ap-south-1 (Lambda, API Gateway,
   Cognito sign-in, S3, CloudFront), defined in Terraform.
4. Evaluate it on 30 frozen questions (20 in scope, 6 out of scope,
   4 adversarial) at two retrieval depths, k = 3 and k = 5.

## 4. Research question and hypotheses

Does retrieving five passages instead of three improve the answers?

- **H1:** mean correctness (0 to 2) is higher at k = 5 (Wilcoxon signed-rank).
- **H2:** citation accuracy is higher at k = 5 (McNemar's test).

Both p-values are adjusted with the Holm method at alpha = 0.05.

## 5. Outcome

| Measure | k = 3 | k = 5 |
|---|---|---|
| Mean correctness | 1.33 | 1.47 |
| Citation accuracy | 0.60 | 0.73 |
| Out-of-scope and adversarial declined | 9 of 10 | 9 of 10 |

k = 5 scored slightly better, but neither difference was statistically
significant (adjusted p = 0.25 for both), so neither hypothesis is supported
at this sample size. Full results, failure analysis and limitations are in the
project report.

## 6. How the request flows

```
Browser (React, Cognito sign-in)
  -> CloudFront -> API Gateway (Cognito authorizer)
  -> Lambda: validate -> retrieve top-k from Bedrock KB -> drop scores < 0.40
             -> build prompt (passages as data) -> Nova Lite (temperature 0)
             -> check every [n] citation -> log to S3 (hashed user id)
  -> answer with numbered citations, or a refusal
```

## 7. Where things are

| Path | Contents |
|---|---|
| `backend/src/fda_assistant/` | Pipeline: `validation.py`, `retrieval.py`, `prompt.py`, `citation.py`, `pipeline.py`, `handler.py` |
| `backend/tests/` | pytest unit tests |
| `frontend/` | React + TypeScript web app |
| `evaluation/` | `questions_30.csv`, `eval_local.py`, `stats.py`, `stats_report.json` |
| `infra/` | Terraform for the deployed stack |
| `corpus/manifest.csv` | Links to the five FDA PDFs (PDFs are not stored in the repo) |

## 8. Live demo

The app is deployed in AWS ap-south-1 behind Cognito sign-in. Self sign-up is
disabled, so access is by an account created by the administrator. The demo
URL and a test login are given in the project report, not in this public
repository.

## 9. Limitations

Five documents, one embedding model, one generation model, one chunking
setup, 30 questions, and scoring by a single AI judge, with my second-pass review of the citation
scores but no independent second rater.
This is a study tool, not regulatory advice.

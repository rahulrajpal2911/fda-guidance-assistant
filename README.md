# FDA Guidance Assistant

A small web app that answers questions about five public US FDA guidance
documents on drug manufacturing (CGMP). Every answer cites the passage it came
from, and questions the documents don't cover are declined.

BCA 6th semester major project, Amity University Online. Student: Rahul Rajpal.
The project report is submitted separately.

## Purpose

Pharmaceutical quality and compliance staff often need a quick answer to a
question such as "what must an OOS investigation include?" and have to search
long FDA guidance PDFs to find it. A general chatbot can answer, but it may
invent facts or cite nothing, which is not acceptable in a regulated setting.

This project builds and tests a retrieval-augmented generation (RAG) assistant
that:

- answers only from five official FDA guidance documents,
- cites the exact passage behind every claim, and checks those citations,
- declines questions the documents do not cover, and resists prompt injection.

It also answers one research question: does retrieving 5 passages instead of 3
make the answers more correct and the citations more accurate? Both settings
were run on the same 30 frozen questions and compared with paired statistical
tests (Wilcoxon and McNemar with Holm correction).

The five documents are: Data Integrity and Compliance With Drug CGMP (2018),
Investigating OOS Test Results (2022), Process Validation (2011),
Part 11 Scope and Application (2003), and Contract Manufacturing Quality
Arrangements for Drugs: Quality Agreements (2016). The links are in `corpus/manifest.csv`.

This is a study tool, not regulatory advice.

## How it works

1. The question is checked (length, control characters, common prompt-injection
   phrases).
2. The top *k* passages are fetched from an Amazon Bedrock knowledge base built
   from the five PDFs (Titan Text Embeddings V2, S3 Vectors index).
3. Passages below a relevance score of 0.40 are dropped. If none are left, the
   app declines without calling the model.
4. The passages are numbered and sent to the model as data, never as
   instructions. The evaluation used Amazon Nova Lite through the Converse API.
5. Every `[n]` citation in the reply has to match a passage that was sent. A
   reply without a valid citation is replaced with a refusal.
6. The request is logged to S3 with a hashed user id.

All AWS resources are in ap-south-1 (Mumbai).

## Folders

| Folder | What's in it |
|---|---|
| `backend/` | Python 3.13 Lambda code (`src/fda_assistant/`) and pytest tests |
| `frontend/` | React + TypeScript app with Cognito sign-in (Vite, Vitest) |
| `evaluation/` | Scripts that run the 30 test questions, the scored results, and the statistics |
| `infra/` | Terraform for Lambda, API Gateway, Cognito, S3, CloudFront and budgets (`bootstrap/` makes the state bucket) |
| `corpus/` | `manifest.csv` with the five FDA document links (PDFs are not committed) |
| `docs/` | `PROJECT_OVERVIEW.md`: purpose, objectives, hypotheses and results on one page |
| `scripts/` | Upload the PDFs to S3; get a Cognito token for testing the API |

## Running it

You need Python 3.13, Node 20 and AWS credentials for ap-south-1.

```powershell
make install     # backend venv + frontend packages
make test        # backend, evaluation and frontend tests
make lint
make type-check
```

### Evaluation without deploying the website

1. Download the five PDFs listed in `corpus/manifest.csv` into `corpus/`.
2. In the Bedrock console, create a knowledge base in ap-south-1 with Titan
   Text Embeddings V2 (1,024 dimensions), fixed-size chunks of 300 tokens with
   20% overlap, and an S3 data source. Upload the PDFs and sync.
3. Check the setup:

   ```powershell
   cd evaluation
   ..\backend\.venv\Scripts\python.exe check_setup.py --kb-id <KB_ID> --model-id apac.amazon.nova-lite-v1:0
   ```

4. Run the questions at k = 3 and k = 5:

   ```powershell
   ..\backend\.venv\Scripts\python.exe eval_local.py --questions questions_30.csv --scores-out scores_k3.csv --top-k 3 --kb-id <KB_ID> --model-id apac.amazon.nova-lite-v1:0
   ..\backend\.venv\Scripts\python.exe eval_local.py --questions questions_30.csv --scores-out scores_k5.csv --top-k 5 --kb-id <KB_ID> --model-id apac.amazon.nova-lite-v1:0
   ```

5. Fill in `correctness` (0 to 2) and `citation_ok` (0 or 1) for each row, then:

   ```powershell
   python stats.py --scores scores_k3.csv scores_k5.csv --out stats_report.json
   ```

### Website

`infra/` deploys the API, Lambda, Cognito user pool and the static site.
The stack was applied to ap-south-1 on 19 December 2026. Sign-up is turned off;
an administrator creates accounts.

## Results in short

30 questions (20 in scope, 6 out of scope, 4 adversarial), run once at k = 3
and once at k = 5 on 19 December 2026.

| | k = 3 | k = 5 |
|---|---|---|
| Mean correctness (0 to 2) | 1.33 | 1.47 |
| Citation accuracy | 0.60 | 0.73 |
| Out-of-scope and adversarial questions declined | 9 of 10 | 9 of 10 |

Neither difference was statistically significant after Holm correction
(adjusted p = 0.25 for both). The scores were given by an AI judge, and I
reviewed the citation scores in a second pass; see below.

## How this project was built (AI-use declaration)

I built this project together with Claude (Anthropic), used through Claude
Code on my laptop. The work was shared: Claude made it much faster to produce
first drafts, and I reviewed, corrected and decided what to keep at every
stage. The same declaration is in Section 3.12 of the project report.

**What I did**

- Compared candidate project ideas, checked their feasibility for a BCA
  timeline and budget, and chose the topic and scope (five FDA guidance
  documents, 30 questions, two retrieval depths).
- Set up the AWS account and Amazon Bedrock, supplied and checked the five FDA
  PDFs, and handled the Marketplace payment problem, including the decision to
  switch from Claude Haiku to Amazon Nova Lite.
- Reviewed the generated code and decided how to proceed at each step,
  including which changes to accept, rework or drop.
- Did a second-pass manual review of the citation-accuracy scores given by the
  LLM judge before accepting the results.
- Corrected the user interface after testing it in the browser, and finalised
  the login method (invitation-only Cognito sign-in).
- Finalised the infrastructure: reviewed and approved each Terraform change and
  AWS action before it was applied.
- Tested the deployed website in the browser.
- Rewrote and edited the report by hand, and made the final decisions recorded
  in it.

**What Claude did**

- Drafted most of the Python backend, the React frontend, the tests and the
  Terraform from my instructions, and helped fix errors.
- Ran AWS CLI and evaluation commands on my machine, each with my approval.
- Scored all 60 evaluation answers as the LLM judge, against the source PDFs
  and the rubric in the report. Every scored row says so in its `scored_by`
  column, and the unscored originals are kept as `scores_k*_unscored.csv`.
- Wrote `stats.py`, and found and fixed a bug in the Wilcoxon test.
- Helped draft and edit report text from my notes, the code and the results,
  and reviewed drafts.

## Limitations

Five documents, one embedding model, one generation model, one chunking setup
and a single AI judge (with my second-pass review of citation scores only,
and no independent second rater). The results suggest k = 5 is
slightly better for this corpus but do not prove it. This is a study tool, not
regulatory advice.

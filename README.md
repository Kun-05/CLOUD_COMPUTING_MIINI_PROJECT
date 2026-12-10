# Serverless E-Commerce Clickstream Analytics & Parallel Processing Using AWS Lambda

> **Course:** Cloud Computing — HPC Lab, Faculty of Computer Science and Engineering (CSE), HCMUT  
> **Instructor:** Assoc. Prof. Thoai Nam  
> **Group:** `Cloud_NPC` — Nguyen Tan Hung (`2352439`) & Phan Tran Quoc Tuan (`2353273`)  
> **Topic:** Serverless Computing (Mini-Project)  
> **Live Public Web App:** [https://prod.d2k96i2vne9bym.amplifyapp.com/](https://prod.d2k96i2vne9bym.amplifyapp.com/)

---

## 1. Project Overview

This mini-project implements and benchmarks a **Serverless Parallel Data Processing Pipeline** on **Amazon Web Services (AWS)** using the [Retailrocket E-Commerce Dataset (Kaggle)](https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset).

Instead of processing millions of clickstream events (`view`, `addtocart`, `transaction`) sequentially on a single long-running server, the dataset is split into independent CSV batches stored in **Amazon S3**, processed concurrently by **AWS Lambda Worker** functions orchestrated via an **AWS Step Functions Map State**, merged by a **Lambda Aggregator** into `summary.json`, and visualized on a static interactive **Dashboard**.

### Verified Dataset Summary (`events.csv`)
| Metric | Verified Value (UTC) |
| :--- | ---: |
| **Total Valid Events** | `2,756,101` *(0 malformed rows)* |
| **Date Range** | `2015-05-03` to `2015-09-18` *(139 days)* |
| **Product Views (`view`)** | `2,664,312` *(96.67%)* |
| **Add to Cart (`addtocart`)** | `69,332` *(2.52%)* |
| **Transactions (`transaction`)** | `22,457` *(0.81%)* |
| **Transaction / View Event Ratio** | `0.84%` *(event ratio, not unique-visitor conversion rate)* |
| **Top 3 Viewed Items** | `#187946` (3,410), `#461686` (2,539), `#5411` (2,325) |

---

## 2. Serverless Architecture

```mermaid
flowchart LR
    CSV["Retailrocket events.csv<br/>(2.75M rows)"] --> Prep["prepare_batches.py<br/>(Local Split & Ground Truth)"]
    Prep --> S3In["Amazon S3<br/>input/&lt;experiment&gt;/batch-*.csv"]
    S3In --> SFN["AWS Step Functions<br/>Map State (MaxConcurrency = 1 / 5 / 10)"]
    SFN --> W1["AWS Lambda Worker 1"]
    SFN --> W2["AWS Lambda Worker 2"]
    SFN --> WN["AWS Lambda Worker N"]
    W1 --> S3Part["Amazon S3<br/>output/&lt;run_id&gt;/partials/*.json"]
    W2 --> S3Part
    WN --> S3Part
    S3Part --> Agg["AWS Lambda Aggregator"]
    Agg --> S3Out["Amazon S3<br/>output/&lt;run_id&gt;/summary.json"]
    S3Out --> Dash["Static Dashboard<br/>(dashboard/index.html)"]
    W1 -.-> CW["Amazon CloudWatch<br/>Logs & Duration Metrics"]
    Agg -.-> CW
```

### Core AWS Services Used
- **Amazon S3:** Private bucket (Block Public Access enabled) storing input CSV batches, intermediate partial JSONs (`partials/`), and final `summary.json` isolated by `run_id`.
- **AWS Step Functions (Standard Workflow):** Orchestrates parallel execution with dynamic `MaxConcurrencyPath` (`1`, `5`, `10`) and exponential-backoff retries.
- **AWS Lambda (Python 3.12):** Minimal-dependency runtime (standard library + pre-installed `boto3`) for `worker`, `aggregator`, and `dashboard-api` functions.
- **Amazon API Gateway (HTTP API v2):** Exposes 6 RESTful routes (`/health`, `/runs`, `/summary`, `/benchmarks`, `POST /run`, `/status`) with origin-locked CORS, rate throttling (`5 req/s`, burst `10`), and `RUN_PASSCODE` gating on `POST /run`.
- **AWS Amplify Hosting:** Publicly hosts `dashboard/index.html` and auto-generated `dashboard/config.js` over HTTPS.
- **AWS IAM:** Three least-privilege execution roles scoped strictly to the project S3 bucket, Lambda functions, Step Functions state machine, and CloudWatch Logs.
- **Amazon CloudWatch:** Captures execution logs, `Duration`, `Init Duration`, and `Max Memory Used`.

---

## 3. Repository Structure

```text
mini-project/
├── infrastructure/
│   ├── template.yaml               # AWS SAM / CloudFormation IaC template
│   └── step_functions_asl.json     # Step Functions Map workflow definition (ASL)
├── lambdas/
│   ├── worker/lambda_function.py       # Parallel CSV batch processor
│   ├── aggregator/lambda_function.py   # Partial JSON merger -> summary.json
│   └── api/lambda_function.py          # Serverless HTTP API backend (6 routes)
├── scripts/
│   ├── prepare_batches.py          # Splits events.csv, creates ground truth & uploads to S3
│   ├── deploy_to_aws.py            # One-command pure-boto3 AWS + API Gateway + Amplify deployer
│   ├── run_benchmark.py            # Runs Concurrency, Batch Size & Memory benchmarks
│   ├── plot_benchmarks.py          # Generates 300-DPI unified benchmark charts
│   ├── plot_architecture.py        # Generates 300-DPI AWS system architecture diagram
│   ├── test_local_pipeline.py      # Synthetic 150k-row end-to-end local verification
│   ├── test_api_lambda.py          # Unit tests for Dashboard API Lambda (9/9 passing)
│   └── verify_real_dataset.py      # Full 2.75M-row local verification vs ground truth
├── dashboard/
│   ├── index.html                  # Live Chart.js dashboard + on-demand AWS pipeline trigger
│   └── config.js                   # Auto-generated API Gateway endpoint config
├── report/
│   ├── Final_Report_Cloud_NPC.pdf  # Compiled 23-page final report (HCMUT LaTeX template)
│   └── HCMUT_Cloud_NPC_Overleaf.zip
├── report_overleaf/                # Full LaTeX source (report.tex, graphics/, refs/)
├── slides/                         # Final presentation slides & demo script
├── results/
│   └── real_full/summary.json      # Verified analytics output on all 2,756,101 real events
├── data/
│   └── .gitkeep                    # Place Kaggle events.csv here (excluded from Git)
├── requirements.txt                # Local Python dependencies (boto3, matplotlib)
├── .gitignore
└── README.md
```

---

## 4. Setup & Local Verification

### Prerequisites
- Python **3.10+** (tested on Python 3.12 / 3.14)
- Install local dependencies:
  ```bash
  pip install -r requirements.txt
  ```

### Step 1 — Download Dataset & Prepare Batches
1. Download `events.csv` from [Kaggle: Retailrocket E-Commerce Dataset](https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset) and place it at `data/events.csv`.
2. Split into batches for all experiments (also generates `_ground_truth.json` for exact accuracy verification):
   ```bash
   # Full 2.75M rows -> 28 batches of 100k rows (Exp 1: Concurrency & Exp 3: Memory)
   python scripts/prepare_batches.py --input data/events.csv --out-dir data/batches_full_100k --batch-size 100000

   # 500k-row slice -> 50 / 10 / 5 batches (Exp 2: Batch Size comparison)
   python scripts/prepare_batches.py --input data/events.csv --out-dir data/batches_exp2_10k  --batch-size 10000  --max-rows 500000
   python scripts/prepare_batches.py --input data/events.csv --out-dir data/batches_exp2_50k  --batch-size 50000  --max-rows 500000
   python scripts/prepare_batches.py --input data/events.csv --out-dir data/batches_exp2_100k --batch-size 100000 --max-rows 500000
   ```

### Step 2 — Run Local Verification
```bash
# Quick synthetic smoke test (150k rows)
python scripts/test_local_pipeline.py

# Full real-dataset verification (2.75M rows across 28 batches -> 100% exact match)
python scripts/verify_real_dataset.py
```

---

## 5. Deploying to AWS

Configure IAM credentials in your terminal *(never commit keys to Git)*:
```powershell
$env:AWS_ACCESS_KEY_ID     = "<YOUR_IAM_ACCESS_KEY_ID>"
$env:AWS_SECRET_ACCESS_KEY = "<YOUR_IAM_SECRET_ACCESS_KEY>"
$env:AWS_DEFAULT_REGION    = "ap-southeast-1"
```

### Option A — One-Command Deploy via `boto3` (Recommended, No SAM CLI Needed)
```powershell
python scripts/deploy_to_aws.py --bucket <GLOBALLY_UNIQUE_BUCKET_NAME> --region ap-southeast-1 --upload-batches --upload-results --run-passcode <YOUR_SECRET_PASSCODE> --deploy-frontend
```
This automatically provisions the private S3 bucket, least-privilege IAM roles, Worker/Aggregator/API Lambda functions, Step Functions State Machine, API Gateway HTTP API, and AWS Amplify Hosting (with CORS locked to the live Amplify HTTPS origin).

### Option B — Deploy via AWS SAM CLI
```bash
cd infrastructure
sam build
sam deploy --guided
```

---

## 6. Running Benchmarks & Plotting Charts

Replace `<BUCKET>` and `<SM_ARN>` with your deployed values:

```powershell
# Experiment 1 — Parallelism (Concurrency = 1, 5, 10 on full 2.75M dataset)
python scripts/run_benchmark.py --bucket <BUCKET> --prefix input/full_100k --state-machine-arn <SM_ARN> --experiment concurrency --concurrencies 1 5 10 --memories 512 --batch-size 100000 --repeats 3

# Experiment 2 — Batch Size (10k vs 50k vs 100k on 500k-row slice, Concurrency = 5)
python scripts/run_benchmark.py --bucket <BUCKET> --prefix input/exp2_10k  --state-machine-arn <SM_ARN> --experiment batch_size --concurrencies 5 --memories 512 --batch-size 10000  --repeats 3
python scripts/run_benchmark.py --bucket <BUCKET> --prefix input/exp2_50k  --state-machine-arn <SM_ARN> --experiment batch_size --concurrencies 5 --memories 512 --batch-size 50000  --repeats 3
python scripts/run_benchmark.py --bucket <BUCKET> --prefix input/exp2_100k --state-machine-arn <SM_ARN> --experiment batch_size --concurrencies 5 --memories 512 --batch-size 100000 --repeats 3

# Experiment 3 — Memory Tuning (512 vs 1024 vs 2048 MB on full 2.75M dataset, Concurrency = 5)
python scripts/run_benchmark.py --bucket <BUCKET> --prefix input/full_100k --state-machine-arn <SM_ARN> --experiment memory --concurrencies 5 --memories 512 1024 2048 --batch-size 100000 --repeats 3

# Generate 300-DPI charts for Final Report & Slides
python scripts/plot_benchmarks.py --input results/benchmark_results.csv --out-dir results/charts
```

---

## 7. Interactive Dashboard

Open `dashboard/index.html` in any modern browser:
1. Click **Load summary.json** and select `results/real_full/summary.json` *(or the `summary.json` downloaded from S3)*.
2. Optionally click **Load benchmark_results.json** to display the concurrency/memory benchmark comparison table and chart.

---

## 8. AWS Cost Governance & Cleanup

- Always enable **AWS Budgets / Billing Alerts** before benchmarking.
- After completing the demo and collecting results:
  1. Empty and delete the S3 bucket.
  2. Delete the Step Functions state machine (`retailrocket-parallel-workflow`).
  3. Delete both Lambda functions (`retailrocket-clickstream-worker`, `retailrocket-clickstream-aggregator`) and their IAM roles.
  4. Deactivate/delete any temporary IAM CLI Access Keys.

# Serverless E-Commerce Clickstream Analytics and Parallel Processing Using AWS Lambda

**University:** Ho Chi Minh City University of Technology (HCMUT – VNU-HCM)  
**Faculty:** Computer Science and Engineering — High Performance Computing Lab (HPC Lab)  
**Course:** Cloud Computing (Semester 1, 2026–2027) | **Instructor:** Assoc. Prof. Thoai Nam  
**Group:** `Cloud_NPC` — Nguyen Tan Hung (`2352439`) & Phan Tran Quoc Tuan (`2353273`)  
**Submission Date:** December 12, 2026

---

## Abstract
This report presents the design, deployment, verification, and empirical benchmarking of a **Serverless Map-Reduce Clickstream Analytics Pipeline** on **AWS (`ap-southeast-1`)** using the real-world **Retailrocket E-Commerce Dataset** (`2,756,101` valid events across 139 days). Across **27 live AWS executions** (0 errors, 100% exact agreement with local ground truth):
- **Parallelism (Exp 1):** Scaling concurrency `1 -> 10` reduces median workflow time from **101.77 s to 16.12 s (6.31x speedup, 170,974 ev/s)** at constant cost (**~$0.0030/run**), bounded by Amdahl's Law (~5.1 s sequential Aggregator).
- **Batch Size (Exp 2):** Over-partitioning into 50 batches of 10k rows is **1.69x slower** and **6.5x more expensive** (`$0.00401` vs. `$0.00061`) than 5 batches of 100k rows due to Step Functions transition fees and S3 fan-in overhead.
- **Memory Power Tuning (Exp 3):** Increasing Lambda RAM `512 -> 1024 MB` halves worker duration (`3,109 ms -> 1,569 ms`) at identical cost (`$0.00297` vs. `$0.00298`), while CloudWatch confirms actual usage is only **114–117 MB** (`Init Duration = 80.81 ms`), proving proportional vCPU scaling.

---

## 1. Verified Dataset Summary (`events.csv`)
| Metric | Verified Value (UTC) |
| :--- | ---: |
| Total Valid Events | `2,756,101` (0 invalid) |
| Product Views (`view`) | `2,664,312` (96.67%) |
| Add to Cart (`addtocart`) | `69,332` (2.52%) |
| Transactions (`transaction`) | `22,457` (0.81%) |
| Transaction / View Event Ratio | `0.84%` |
| AWS Verified Run ID | `memory-b100000-c5-m2048-r3-20261209T131703` |

---

## 2. Empirical AWS Benchmark Summary (Median of 3 Repeats)

### Experiment 1 — Parallelism (2.75M rows, 28 batches × 100k, 512 MB)
| Concurrency | Workflow (median) | Speedup | Efficiency | Avg Worker | Aggregator | Throughput (ev/s) | Est. Cost |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 101.77 s | 1.00x | 100.0% | 3,256 ms | 5,329 ms | 27,081 | $0.00301 |
| 5 | 25.91 s | 3.93x | 78.6% | 3,223 ms | 5,027 ms | 106,393 | $0.00300 |
| 10 | 16.12 s | 6.31x | 63.1% | 3,227 ms | 5,108 ms | 170,974 | $0.00300 |

### Experiment 2 — Batch Size (500k rows, Concurrency = 5, 512 MB)
| Batch Size | Batches | Workflow (median) | Avg Worker | Aggregator | Throughput (ev/s) | Est. Cost |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 10,000 | 50 | 7.33 s | 317 ms | 2,305 ms | 68,231 | $0.00401 |
| 50,000 | 10 | 4.76 s | 1,534 ms | 984 ms | 104,976 | $0.00099 |
| 100,000 | 5 | 4.33 s | 3,136 ms | 806 ms | 115,420 | $0.00061 |

### Experiment 3 — Memory Tuning (2.75M rows, 28 batches × 100k, Concurrency = 5)
| Worker RAM | Workflow (median) | Avg Worker | Worker Speedup | Aggregator | Throughput (ev/s) | Est. Cost |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 512 MB | 25.04 s | 3,109 ms | 1.00x | 4,648 ms | 110,068 | $0.00297 |
| 1024 MB | 15.48 s | 1,569 ms | 1.98x | 4,693 ms | 178,043 | $0.00298 |
| 2048 MB | 11.54 s | 895 ms | 3.47x | 4,703 ms | 238,913 | $0.00308 |

---

## 3. Embedded Evidence & Figures
- `../results/screenshots/02_aws_step_functions.png` — AWS Step Functions Graph View (28-batch Map-Reduce)
- `../results/screenshots/01_aws_s3.png` — Amazon S3 Bucket (`partials/` & `summary.json`)
- `../results/screenshots/03_aws_cloudwatch_logs.png` — CloudWatch Logs (`Init Duration = 80.81 ms`, `Max Memory Used = 114 MB`)
- `../results/screenshots/summary.png` & `benchmark.png` — Interactive Dashboard
- `../results/charts/exp1_concurrency.png`, `exp2_batch_size.png`, `exp3_memory_cost.png` — 300-DPI Benchmark Charts

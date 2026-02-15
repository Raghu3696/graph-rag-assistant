"""
ingest_sample_data.py — Load demo documents for all 5 use cases.
Usage:  python scripts/ingest_sample_data.py [--base-url http://localhost:8000]
"""
import asyncio
import argparse
import sys
import httpx

BASE_URL = "http://localhost:8000"

SAMPLES = [
    {
        "use_case": "enterprise",
        "filename":  "enterprise_remote_work_policy.txt",
        "content":   """\
# Remote Work Policy — Version 3.2 (2024)

## 1. Eligibility
All full-time employees who have completed their 90-day probation are eligible for
up to 3 days per week remote work. Part-time employees may work remotely up to 50%
of scheduled hours pending manager approval.

## 2. Equipment & Security
- Company-issued laptops with full-disk encryption (AES-256) are required.
- VPN connection is mandatory for accessing internal systems.
- Multi-factor authentication (MFA) is required on all corporate accounts.
- Personal devices must be enrolled in MDM (Mobile Device Management) before use.

## 3. Data Protection (GDPR / CCPA Compliance)
- Personal data must not be stored on personal devices without DLP approval.
- Video call recordings require explicit participant consent.
- Data transfers outside the EU must use SCCs or Adequacy Decision mechanisms.
- California employees have the right to opt-out of personal data sales per CCPA §1798.120.

## 4. Performance & Availability
- Core hours: 10:00–15:00 employee local time.
- Response time SLA: 2 hours during core hours, 4 hours outside.
- Weekly team check-ins are mandatory regardless of work location.

## 5. Expense Reimbursement
- Internet: Up to $50/month with receipt.
- Home office equipment: Up to $500 one-time allowance after 6 months employment.
- Co-working space: Pre-approved locations only, up to $200/month.
""",
    },
    {
        "use_case": "cloud",
        "filename":  "aws_architecture_guide.txt",
        "content":   """\
# AWS Architecture Guide — Compute Patterns 2024

## Serverless: AWS Lambda
- Best for: Event-driven workloads, API backends, scheduled jobs
- Pricing: $0.20 per 1M requests + $0.0000166667 per GB-second
- Limits: 15-minute max duration, 10 GB memory, 1000 concurrent (soft)
- Cold starts: 100ms–2s depending on runtime (Node.js/Python fastest)
- Use with: API Gateway, SQS, EventBridge, S3 triggers

## Containers: AWS Fargate
- Best for: Long-running services, microservices, batch jobs > 15 min
- Pricing: $0.04048/vCPU-hour, $0.004445/GB-hour
- No EC2 management overhead; Fargate manages the underlying infrastructure
- Works with ECS and EKS
- Ideal for: Web APIs, background workers, ML inference

## VMs: EC2
- Best for: Stateful apps, custom OS/kernel requirements, sustained high compute
- Pricing: Varies by instance; t3.medium = ~$0.0416/hour on-demand
- Savings Plans reduce cost 40–60% vs on-demand with 1–3 year commitment
- Reserved Instances for predictable baseline workloads

## Decision Framework
| Factor         | Lambda      | Fargate     | EC2          |
|----------------|-------------|-------------|--------------|
| Duration       | < 15 min    | Any         | Any          |
| Cold starts    | Yes         | Low         | None         |
| Cost (burst)   | Lowest      | Medium      | Highest      |
| Ops overhead   | None        | Low         | High         |
| State          | Stateless   | Ephemeral   | Persistent   |

## Cost Optimisation
1. Use Lambda Power Tuning to find optimal memory size
2. Enable Fargate Spot for fault-tolerant workloads (up to 70% savings)
3. Use EC2 Spot Instances for batch/ML training (up to 90% savings)
4. Enable Compute Optimizer for right-sizing recommendations
""",
    },
    {
        "use_case": "incident",
        "filename":  "incident_runbook.txt",
        "content":   """\
# Incident Runbook: Database Outage Response

## Severity Levels
- P1: Complete service outage — all users affected
- P2: Partial outage — >25% users affected
- P3: Degraded performance — <25% affected

## Step 1: Initial Triage (0–5 min)
1. Page on-call SRE via PagerDuty
2. Open #incident-YYYY-MM-DD Slack channel
3. Check monitoring dashboard (Datadog / Grafana)
4. Confirm scope: affected regions, error rate, latency P99

## Step 2: Common Root Causes & Fixes

### A. Connection Pool Exhaustion
Symptoms: "too many clients" errors, latency spike
Fix:
  - Check active connections: `SELECT count(*) FROM pg_stat_activity;`
  - Kill idle connections older than 30 min
  - Temporarily increase max_connections and restart PgBouncer
  - Long-term: implement connection pooling properly

### B. Replication Lag
Symptoms: Stale reads, replica falling behind
Fix:
  - Monitor: `SELECT now() - pg_last_xact_replay_timestamp() AS lag;`
  - If lag > 60s: redirect reads to primary temporarily
  - Check replica disk I/O; increase IOPS if near limit
  - Check network bandwidth between primary and replica

### C. Disk Space
Symptoms: DB refusing writes, "no space left on device"
Fix:
  - Emergency: DELETE old audit logs with retention > 90 days
  - Run VACUUM to reclaim dead tuple space
  - Expand EBS volume (no downtime with elastic volumes)
  - Set up CloudWatch alert at 80% disk usage

## Step 3: Communication
- 15-min update cadence in incident channel
- Customer status page update within 30 min of P1 declaration
- Executive summary within 1 hour

## Step 4: Resolution & Post-Mortem
- Confirm fix deployed and metrics normal for 15 min
- Post-mortem within 48 hours (blameless, 5-whys methodology)
- Action items assigned with owners and due dates
""",
    },
    {
        "use_case": "policy",
        "filename":  "gdpr_ccpa_comparison.txt",
        "content":   """\
# GDPR vs CCPA: Compliance Analysis

## Scope
| Aspect          | GDPR (EU)                        | CCPA (California)                     |
|-----------------|----------------------------------|---------------------------------------|
| Applies to      | Any org processing EU residents  | Businesses with >$25M revenue, or     |
|                 | data, regardless of location     | data of >100K consumers, or           |
|                 |                                  | 50%+ revenue from selling data        |
| Data subjects   | All EU residents                 | California consumers only             |

## Key Consumer Rights
| Right                  | GDPR           | CCPA           |
|------------------------|----------------|----------------|
| Access                 | ✓ Article 15   | ✓ §1798.100    |
| Deletion               | ✓ Article 17   | ✓ §1798.105    |
| Portability            | ✓ Article 20   | Partial        |
| Opt-out of sale        | N/A            | ✓ §1798.120    |
| Non-discrimination     | Implicit       | ✓ §1798.125    |
| Correct inaccuracies   | ✓ Article 16   | ✓ 2023 update  |

## Legal Basis for Processing
- GDPR: Requires explicit lawful basis (consent, contract, legitimate interest, legal obligation)
- CCPA: No lawful basis requirement; opt-out model for data sales

## Contradiction / Gap Alert
GDPR legitimate-interest processing (Article 6(1)(f)) may conflict with CCPA opt-out right.
A user who hasn't opted out under CCPA may still have a GDPR erasure right, requiring deletion
even if the business relies on legitimate interest — requiring case-by-case balancing tests.

## Breach Notification
- GDPR: 72 hours to supervisory authority (Article 33), "without undue delay" to individuals
- CCPA: No general breach notification; covered by California Civil Code §1798.82 separately

## Penalties
- GDPR: Up to €20M or 4% of global annual turnover (whichever is higher)
- CCPA: $2,500 per unintentional violation, $7,500 per intentional violation; $100–750 per consumer per incident in private actions
""",
    },
    {
        "use_case": "research",
        "filename":  "transformer_rnn_survey.txt",
        "content":   """\
# Survey: Transformers vs RNNs for Sequential Data

## Overview
This survey compares Transformer and Recurrent Neural Network architectures across
NLP, time-series, and biological sequence tasks (2017–2024).

## Core Architecture Differences
| Property            | Transformers                    | RNNs (LSTM/GRU)              |
|---------------------|---------------------------------|------------------------------|
| Parallelism         | Full (attention over all tokens)| Sequential — limits GPU use  |
| Long-range deps     | O(1) via attention heads        | O(n) — vanishing gradient    |
| Memory complexity   | O(n²) attention                 | O(n) hidden state            |
| Inductive bias      | None (permutation equivariant)  | Strong sequential bias        |
| Training speed      | Fast (parallel)                 | Slow (sequential)            |

## Benchmark Results

### NLP — GLUE Benchmark (2024)
- BERT-large (Transformer): 87.1 average
- Bi-LSTM + attention baseline: 79.4 average
- Mamba (SSM hybrid): 85.3 average

### Time Series — ETTh1 Dataset
- PatchTST (Transformer): MAE 0.370, MSE 0.385
- N-BEATS (MLP-based): MAE 0.397, MSE 0.431
- LSTM-seq2seq: MAE 0.423, MSE 0.456

### Long-range Dependency Tasks
- Longformer (sparse attention): 94.8% on Long Range Arena
- Vanilla LSTM: 58.2% (catastrophic forgetting at 4000+ tokens)

## Key Findings
1. Transformers dominate NLP for sequences > 512 tokens
2. For sequences < 128 tokens and streaming data, LSTMs remain competitive
3. State Space Models (Mamba, S4) offer Transformer-quality with linear complexity
4. Hybrid architectures (e.g., RWKV) show promise for resource-constrained settings

## Conclusion
Transformers are the de-facto choice for most sequence tasks with sufficient compute.
However, SSMs represent a promising research direction that may close the efficiency gap.
RNNs remain relevant for online/streaming inference where latency is critical.
""",
    },
]


async def ingest_all(base_url: str):
    async with httpx.AsyncClient(base_url=base_url, timeout=120) as client:
        # Health check
        resp = await client.get("/health")
        if resp.status_code != 200:
            print(f"❌ Backend not reachable at {base_url}")
            sys.exit(1)
        print(f"✅ Backend reachable at {base_url}\n")

        for sample in SAMPLES:
            filename = sample["filename"]
            use_case = sample["use_case"]
            content  = sample["content"].encode()
            print(f"Uploading [{use_case}] {filename} ...")
            try:
                resp = await client.post(
                    "/api/documents/upload",
                    files={"file": (filename, content, "text/plain")},
                    data={"use_case": use_case, "build_graph": "true"},
                )
                resp.raise_for_status()
                r = resp.json()
                print(
                    f"  ✅ {r['chunks_created']} chunks · "
                    f"{r['vectors_stored']} vectors · "
                    f"{r['graph_entities']} graph entities"
                )
            except httpx.HTTPStatusError as exc:
                print(f"  ❌ HTTP {exc.response.status_code}: {exc.response.text[:200]}")
            except Exception as exc:
                print(f"  ❌ {exc}")

        print("\n🎉 Sample data ingestion complete!")
        print("   Open the app and start asking questions.")


def main():
    parser = argparse.ArgumentParser(description="Ingest sample documents into the RAG system")
    parser.add_argument("--base-url", default=BASE_URL, help=f"API base URL (default: {BASE_URL})")
    args = parser.parse_args()
    asyncio.run(ingest_all(args.base_url))


if __name__ == "__main__":
    main()

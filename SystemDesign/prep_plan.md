# System Design Prep Plan

Original 7-day plan drafted after the DSA review cycle completed
(2026-10-07), tailored to the user's profile: 20+ years experience,
staff/principal trajectory, deep fintech/core-banking expertise
(built FinSync — a core banking ledger from scratch at GXS
Bank/SuperBank Indonesia, ~800K txns/day), prior Amadeus Principal
Engineer background (C++ microsecond-latency systems, Kafka at
scale).

Each day's session is logged as its own Q&A-style markdown file in
this folder (mirroring `finsync_deep_dive.md`'s format): mock-
interviewer-style questions, the user's own answers, refinements, and
a self-rating, so nothing has to be re-derived from scratch later.

## Status legend
- ✅ Done
- 🔄 In progress / partially covered
- ⏳ Not started

## Plan

| Day | Topic | Status | Log file |
|---|---|---|---|
| 1 | Fundamentals refresher (CAP/PACELC, consistency models, replication, partitioning strategies) — framed entirely against FinSync, not abstract theory | ✅ | `finsync_deep_dive.md` (Q1: CAP/PACELC + single-writer serialization; Q2: outbox pattern + idempotency + error classification; Q13: consistency models/replication/partitioning strategies) |
| 2 | Classic warm-up problem — Design a URL Shortener | ✅ | `url_shortener.md` (requirements, capacity estimation, API design, architecture, short-code-generation deep dive) |
| — | (Unplanned addition) Caching deep-dive — staleness/latency trade-offs, consistency strategies, dual-write problem, TTL, LRU/LFU eviction trade-offs | ✅ | `caching_deep_dive.md` (added alongside the LRU Cache DSA implementation) |
| 3 | FinSync deep-dive as signature case study — **exhaustive, multi-session scope** per explicit user request: architecture, code organization/SOLID principles, HTTP framework choices, rate limiter, circuit breaker, RDS sizing, cache IOPS, Grafana/Prometheus observability, Kafka provisioning/choke points, Redis, retry strategies | ✅ | `finsync_deep_dive.md` — Q1-Q12, all agreed scope items covered (architecture, SOLID, HTTP framework, rate limiter/circuit breaker, RDS sizing, buffer pool/IOPS, goroutines/observability, Kafka outbox/relay + choke points, Redis locking + Redlock) |
| 4 | Payments/idempotency/Saga-vs-2PC | ✅ | done — see `payments_saga_deep_dive.md` |
| 5 | Breadth question outside fintech (e.g. a non-financial large-scale system) | ✅ | `job_scheduler.md` — Design a Distributed Job Scheduler/Cron Service: exactly-once impossibility, row/group-level leasing, scan efficiency (indexing, timing wheels, adaptive batching), recurring-job drift/DST, retry policy, architecture |
| 6 | Distributed systems internals (Raft/Paxos, multi-region) | ⏳ | not started |
| 7 | Mock interview + leadership/STAR narrative prep | ⏳ | not started |

## Open action items (flagged mid-session, not yet resolved)

- Verify FinSync's actual AWS RDS Multi-AZ failover behavior with the
  infra team (raised during the Day 1 CAP/PACELC discussion — user
  didn't know the real answer at the time).

- Day 6 (distributed systems internals: Raft/Paxos, multi-region) should
  be paired with FinSync's own infra topics (RDS sizing, cache IOPS,
  Grafana/Prometheus, Kafka provisioning/choke points, Redis, retries —
  the remaining FinSync deep-dive scope) rather than done in isolation,
  since the concepts reinforce each other. Planned for a later session.

## Separate, parallel track (explicitly distinct from the above)

- **Go best-practices narrative-building**: reviewing Go
  best-practice articles (paywalled Medium) against actual FinSync
  code, purely to prepare "this is what I did to follow X practice"
  interview narratives. Explicitly NOT modifying FinSync code. No
  FinSync source or paywalled article text is ever pasted or
  committed — only the user's own curated Q&A answers go into the
  repo (resolves both IP and copyright concerns). Target file:
  `SystemDesign/golang_patterns.md` (not yet created).

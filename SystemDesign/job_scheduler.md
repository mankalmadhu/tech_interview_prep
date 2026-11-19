# Design a Distributed Job Scheduler / Cron Service — Interview Prep (Day 5: Non-Fintech Breadth)

Standard framework applied to a generic (non-fintech) breadth question, to
show range beyond the FinSync/core-banking domain.

---

## 1. Scenario & Requirements

**Scenario**: clients schedule jobs (one-off at a specific timestamp, or
recurring via cron expression). On trigger, the scheduler invokes a target
action — an HTTP webhook callback, or a message published to a queue/topic.
Scale: millions of scheduled jobs, thousands of executions/sec at peak.

**Functional**:
- Schedule once-off or recurring (cron-expression) jobs.
- Target action: HTTP callback or queue/topic publish.
- Cancel/update a scheduled job; query execution history/status.

**Non-functional**:
- **At-least-once execution**, not exactly-once (see Q1 below for why).
- Jobs fire within a bounded delay window of their scheduled time (soft
  real-time, not hard).
- Horizontally scalable, no single point of failure in the dispatch path.
- **Out of scope**: job *execution* logic itself — this is a trigger/dispatch
  system, not a general compute/DAG engine (contrast with Airflow/Spark).

**Scope clarification** (user's own, correctly stated up front): the
scheduler's responsibility ends at successfully invoking the callback/queue
publish — what the callback does internally (its own retries, idempotency,
business logic) is the callback owner's problem, not the scheduler's.

---

## Q&A Log

### Q1: Why is exactly-once execution fundamentally impossible to guarantee, even with a perfect internal design?

**A**: Because the side effect crosses a network boundary (HTTP webhook, or
Kafka produce). Any acknowledgment over an unreliable network is itself just
another message that can be lost — if a call times out, there's no way to
distinguish "the action never happened" from "the action happened but the ack
was lost" (the generalized **two generals problem**). This is true for both the
Kafka-produce case (broker ack lost/delayed) and the HTTP-webhook case
(callback may have processed the request and crashed before its `200 OK`
made it back). The only sane industry answer is retry (at-least-once) +
idempotent receiver, never true exactly-once on the sender side.

User independently caught the parallel **dual-write problem** if the
scheduler tried to write to a DB *and* produce to Kafka as two separate
operations (same trap as FinSync's outbox pattern) before this question was
even fully posed.

**Rating**: (folded into Q2 below — same session, not separately rated)

---

### Q2: How do you make the "wake up at the right time" trigger mechanism horizontally scalable without duplicate/missed job execution?

**A (refined through Socratic correction)**:

1. **Naive first instinct**: in-memory map (scheduled time → job list) built
   at app start, polled by a goroutine. Correctly identified as broken for
   multi-instance deployments — the map needs a durable backing store
   (DB/Redis), and multiple instances each holding the full unsharded job
   list would all independently fire the same due job. Correctly reasoned
   this is "safe but wasteful" (at-least-once tolerates it, but N instances
   firing every job means N× the downstream traffic for 1× the useful work).

2. **Static partitioning + Redis lock**: proposed partitioning job types
   (HTTP vs Kafka) at the DB level, then using a Redis lock/token within a
   partition. Correctly identified — when pushed — that a single global
   lock per partition fully serializes that partition (same bottleneck
   shape as FinSync's `RelayLock` single-active-scanner pattern from Q10/
   Q11), then self-corrected to a token-bucket/semaphore model (K concurrent
   holders) for bounded parallelism.

3. **Industry-standard alternative taught**: **row-level leasing** (Quartz
   clustering / Temporal / Airflow pattern) — `claimed_by` +
   `lease_expires_at` columns, claimed atomically via a single
   `UPDATE ... WHERE lease expired ... RETURNING *` (or
   `SELECT ... FOR UPDATE SKIP LOCKED`). No external lock service needed;
   the DB's own row-level concurrency control is the coordination
   mechanism. Traced the exact atomicity argument (same shape as the
   Redis GET/DEL race from Q11): a single UPDATE statement is one
   indivisible operation, so two concurrent claimers can never both
   successfully match+update the same row — whichever's update lands first
   makes the row stop matching the WHERE clause for the other.

4. **UPDATE+RETURNING vs SELECT FOR UPDATE SKIP LOCKED — tradeoff
   correctly reasoned to completion**:
   - `UPDATE...RETURNING`: claim+read atomic, transaction commits
     immediately, lock held for microseconds. Chosen as the right fit here
     because job dispatch involves a slow external network call (HTTP/
     Kafka) that should never happen inside an open DB transaction — direct
     callback to Q9's long-running-transaction/checkpoint-stall discussion.
   - `SELECT FOR UPDATE SKIP LOCKED`: lock tied to a live transaction/
     connection; if that connection crashes, the DB detects and rolls back
     almost immediately — **faster crash recovery** than a fixed lease
     window, but only by holding the transaction open for the full
     processing duration, reintroducing the long-running-transaction risk.
   - Lease-based claiming deliberately trades "instant recovery" for
     "short, cheap transactions" — bounded-but-nonzero recovery delay
     (tunable via lease duration) in exchange for never blocking the DB
     with an in-flight network call.
   - Confirmed independently: once `now() > lease_expires_at`, **any**
     instance (not just the original claimer) can reclaim the row on its
     next poll — the self-healing recovery mechanism.

5. **Applied back to FinSync, correctly caveated**: asked whether FinSync's
   `RelayLock` (Redis-based single-scanner lock from Q10/Q11) could simply
   be replaced by this same row-level lease pattern, eliminating Redis
   entirely. Correctly self-corrected after being pushed on the distinction:
   naive per-*row* claiming would let two instances claim *different
   individual rows of the same account* concurrently, reintroducing the
   exact cross-instance ordering violation risk established in Q10-Q12 —
   worse, in fact, than the current design, since even the "whole batch as
   one ordered blob" mitigation disappears once rows can be split across
   claimers. Correctly concluded the fix that *would* work: claim at the
   **account/group level** (a `claimed_by`/`lease_expires_at` on a per-
   account tracking row), not the individual relay-row level — this
   eliminates the Redis dependency **and** is a genuine improvement over
   today's design (true multi-account parallelism, vs. one global scanner),
   while still preserving per-account strict ordering.

**Rating**: 3/5 (strong architectural instincts throughout — reached the
right static+dynamic hybrid, the lease mechanism, and the FinSync
application independently or with one correction each; needed the
row-vs-group-level claiming distinction pointed out rather than catching it
unprompted)
**Date**: 2026-11-19

### Q3: Scan efficiency — finding due jobs cheaply at scale, and fixing the degenerate batch-size-1 problem

**A**: A plain B-tree index on `next_run_time` already makes the due-job query
an efficient leading-edge range scan (`O(log n + k)`), independent of total
table size — correctly conceded this makes an application-level cache
unnecessary for query *cost*. The one place a cache (or reducing read fan-out
generally) genuinely helps is **read QPS volume** from many polling instances
hitting the DB every cycle — a different problem (connection/throughput
pressure, same shape as FinSync Q6's connection-pool math) than query cost,
and only worth solving once proven to be the actual bottleneck, not by default.

**Additional mechanisms taught**: hierarchical timing wheels (Netty/Linux
kernel timers/Kafka purgatory — O(1) amortized per tick via time-bucketed
slots, vs re-scanning the due-set every cycle) and time-range table
partitioning (keeps the actively-scanned partition small regardless of total
historical job count; cheap archival of old partitions).

**Degenerate batch-size-1 problem** (raised as a general pattern, prompted by
dissatisfaction with FinSync's own account-grouped batching — noted as a
separate discussion, not relitigated here): root cause identified correctly —
a fixed-interval "wake up every N seconds, flush whatever's accumulated"
model is completely decoupled from each key's actual arrival rate, so quiet
keys degenerate to batch-of-1 and bursty keys may flush prematurely mid-burst.
**Fix taught**: adopt the standard Kafka-producer pattern — per-key
accumulating buffer, flush on **`batch.size` OR `linger.ms`, whichever first**
— decouples flush timing from a single global tick entirely. Correctly
identified the direct cost of raising `linger.ms` (added latency, traded
against better batch sizes) and independently flagged a deeper, genuinely
separate topic (dynamically auto-tuning batch/linger thresholds based on
real-time traffic, analogous to TCP congestion control) — correctly tabled
for a future session rather than pursued here.

**Rating**: 4/5
**Date**: 2026-11-19

---

### Q4: Recurring-job correctness (drift, DST) + retry/backoff policy + architecture summary

**Drift handling**: correctly reasoned (after a nudge distinguishing it from
a different, out-of-scope cross-job-dependency concern the user also raised)
that computing each next occurrence from the **originally scheduled time**,
not actual fire time, prevents cumulative drift under small/transient delays
— the same distinction as Java's `scheduleAtFixedRate` (anchored to schedule)
vs `scheduleWithFixedDelay` (anchored to actual completion, used when
overlapping runs must be prevented). The cross-job-dependency scenario raised
(job B's scheduling depending on job A) was correctly scoped out as workflow
orchestration (an Airflow-DAG-layer concern), not this trigger/dispatch
system's job.

**Timezone/DST handling**: correctly identified that a fixed UTC offset
cached once would break across a DST transition (the local civil-time offset
shifts by an hour, e.g. UTC+5 in winter vs UTC+4 in summer), silently firing
the job an hour off from the intended local wall-clock time. Correct fix: re-
resolve the wall-clock time against the IANA tz database on every occurrence
computation, rather than blindly incrementing a stored UTC timestamp. Taught
the two remaining named edge cases: "spring forward" (target wall-clock time
doesn't exist that day) and "fall back" (target wall-clock time occurs
twice) — both need an explicit policy (skip on gap, fire-once-on-overlap is
the common default).

**Retry/backoff policy**: given directly, correctly structured and complete
on the first pass — classify errors as retryable (transient: timeout,
network failure) vs non-retryable (config errors: bad job def, missing
topic) exactly mirroring FinSync's Q2 typed-error classification; retryable
errors get **exponential backoff with jitter** (correctly named jitter
specifically, to avoid synchronized thundering-herd retries across many
jobs), bounded by a per-job-configurable max-attempts, after which the job is
marked failed and alerted — non-retryable errors fail fast and alert
immediately without wasting retry attempts.

**Architecture summary** (tying every piece from Q1-Q4 together): Client API
→ Jobs DB (schedule + cron expr/tz + claim/lease columns + retry state,
indexed/partitioned on `next_run_time`) → N polling scheduler instances doing
atomic lease-claiming → Dispatcher (webhook/Kafka invoke) → on success,
tz-aware next-occurrence recompute anchored to scheduled time; on failure,
classify + backoff-or-fail-fast → Monitoring/alerting on lag and exhausted
retries.

**Day 5 status**: ✅ complete.

**Rating**: 4/5 (final combined rating for recurring-job correctness +
retry/backoff + architecture synthesis — strong, complete session overall)
**Date**: 2026-11-19

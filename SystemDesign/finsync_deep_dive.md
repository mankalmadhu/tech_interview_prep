# FinSync Deep Dive — Interview Prep

Curated Q&A for defending FinSync (core banking ledger) under interview-level
scrutiny: architecture, code organization/SOLID, HTTP framework, rate
limiter, circuit breaker, RDS sizing, cache IOPS, Grafana/Prometheus, Kafka
provisioning/choke points, Redis, retries, and more.

No proprietary source code is stored here — only abstracted talking points.

---

## Open Items To Verify (before interviews)

- [x] **RDS Multi-AZ failover behavior during an actual network partition**:
  resolved in Q6 — standard RDS MySQL Multi-AZ is one primary + one
  non-readable synchronous standby, DNS-based failover on primary death
  (~1-2 min), not a distributed quorum cluster (contrast with Aurora's 6-way/
  3-AZ, 4/6 write quorum). Favors Consistency (synchronous standby) with a
  bounded Availability gap during the failover window itself.

---

## Q&A Log

### Q1: Why single-writer serialization instead of distributed locking?

**A (refined)**: A ledger has zero tolerance for balance corruption or race
conditions. Distributed locking (e.g., a global lock) introduces its own
failure modes (lock-holder crashes, can't guarantee strong correctness) and
doesn't eliminate contention — it just moves it. Database transactions
alone, under heavy concurrent writes to the same account, cause lock
contention that degrades throughput. The single-writer pattern — partitioned
by account ID via Kafka — ensures serialized writes *per account* (not
globally), so ~98% of accounts get real-time balance updates, with only a
small number of very high-transaction-volume ("hot") accounts experiencing
higher lag under load.

**Framing distinction (important)**: This is better described via **PACELC**,
not CAP — there's no network partition in play during normal hot-account
contention, so it's a **Latency vs Consistency** trade-off (favoring
Consistency), not an Availability vs Consistency trade-off. CAP's
partition-tolerance trade-off (Availability vs Consistency) would apply
specifically during an actual network partition event, e.g., AWS RDS
Multi-AZ losing connectivity between primary and standby — see Open Items
above.

**Mechanism nuance**: Kafka topic is partitioned by account ID, so writes to
different accounts are processed in parallel by different partition
consumers, while writes to the *same* account are strictly serialized
within that partition — giving per-account single-writer semantics at
global scale, not a single global bottleneck writer.

**Rating**: 3/5 (solid core answer, needed refinement on CAP vs PACELC
framing; RDS Multi-AZ behavior still unverified)
**Date**: 2026-10-08

---

### Q2: What problem does the outbox pattern solve in FinSync, and why not just publish to Kafka directly after the DB commit?

**A (refined)**: Two distinct problems solved together:

1. **Why defer balance updates at all** (not inline with the PIB write):
   updating balance in the same transaction as the posting instruction batch
   (PIB) causes DB lock contention on hot accounts under heavy concurrent
   traffic. So the PIB transaction only appends an event to an outbox table
   (same local transaction, cheap append-only insert) instead of touching
   the balance directly.

2. **The dual-write problem**: if you publish directly to Kafka right after
   the DB commit (two separate systems, two separate operations), the DB
   commit can succeed while the Kafka publish fails — silently losing a
   balance update forever. Unacceptable on a ledger. The outbox pattern
   avoids this by making "record the event" part of the same atomic
   transaction as the business write; a separate poller/scheduler later
   reads unprocessed outbox rows and publishes them to Kafka asynchronously,
   batched by account ID.

**Follow-up: duplicate delivery / idempotency.** The outbox poller can crash
after publishing to Kafka but before marking the row processed, causing a
duplicate publish (also possible via lost producer acks, consumer group
rebalances, etc.). FinSync's consumers are idempotent by design:
- The balance `UPDATE` (`balance = balance + delta`) and an append-only
  insert into a balance time-series table happen in **one DB transaction**.
- The time-series table has a **unique constraint on (account_id, txn_id)**.
- On a duplicate event, the unique constraint violation causes the **entire
  transaction to roll back** — including the balance increment — so the
  balance is never double-applied. This works because both writes share one
  transaction boundary, not because the constraint alone protects balance.

**Follow-up: error classification.** All consumers propagate **typed
errors** from the repository/storage/Kafka/S3 layers (e.g., a specific
constraint-violation error type) up to the business/use-case layer, which
owns the retryable-vs-non-retryable decision. A constraint-violation error
is treated as an **expected, non-retryable** condition (a benign duplicate)
— the use case acks the Kafka message and moves on, rather than retrying or
escalating. Retry policy is deliberately a business-layer concern, not
baked into the storage layer.

**Rating**: 4/5 (strong, coherent multi-layer answer: outbox rationale,
idempotency mechanism, and error-classification architecture all connected
correctly)
**Date**: 2026-10-08

---

### Q3: How is FinSync's codebase organized (layers/packages), and where do SOLID principles actually show up in that structure — not as abstract theory, but as a concrete design decision you made?

**A (refined)**: Layered architecture:

- **`handler`** (entry layer): API handlers, Kafka consumers, schedulers.
  Each handler typically maps to one usecase (rarely more than one, when
  handlers are closely functionally related).
- **`usecase`** layer: business logic, one layer below handlers.
- **Leaf layers**: `repository` (DB, Redis, S3 implementations) and
  `outbound` (async message/event publishing — Kafka today, but designed
  to work with any queue or API). Both are near-leaf: they take a DTO
  from the usecase (via an interface call) and work with their own
  specific dependency (MySQL, Kafka, S3, etc.) in isolation.
- **`dao`/`dto`** package: shared structs used across layers.
- **Composition root**: `server.go` wires up all dependencies at startup
  into a global key-value map, keyed so each dependency is registered
  exactly once — an idempotent container shared across flows that need
  the same dependency.
- Handlers and usecases depend on **interfaces**, not concrete classes
  (Dependency Inversion); each layer is independently unit-testable.

**SOLID mapping**:
- **S**: each layer has one specific responsibility (handler = entry/
  routing, usecase = business logic, repository/outbound = one specific
  external dependency each).
- **O**: changes within one layer/module don't require touching others —
  extend without modifying.
- **I**: dependencies expose small, specific interfaces (e.g. a specific
  DB repo interface, a specific Redis wrapper interface), not one large
  catch-all interface.
- **D**: handlers/usecases depend on interfaces, concrete implementations
  injected at startup via `server.go`'s dependency map.
- **L** (follow-up, initially couldn't produce an example): the clearest
  proof-point is that unit tests substitute **mock implementations** for
  real repository/outbound interfaces with **zero usecase-code changes**
  — the mock honors the same behavioral contract (same error types, same
  return semantics), not just the same method signature. That substitutability
  *is* LSP holding. Conversely, a concrete **risk** was identified: the
  `outbound` interface is designed to support swapping delivery mechanisms
  (Kafka today, could be a different queue/API later) — if a future
  implementation changed the delivery guarantee (e.g., at-least-once →
  at-most-once) while keeping the same method signature, that would
  silently violate LSP for consumers built assuming idempotent-redelivery
  semantics. Interfaces need to document/enforce behavioral contracts
  (not just signatures) for substitution to stay safe.

**Rating**: 4/5 (thorough real-world architecture answer covering S/O/I/D
immediately; L required a follow-up nudge but landed cleanly once
grounded in the "tests substitute mocks with zero usecase changes"
framing)
**Date**: 2026-11-09

---

### Q4: What HTTP framework does FinSync use, and what drove that choice?

**A (refined, grounded by reading `fin-sync/server/serve.go` and vendored
Servus v2 source)**: Servus v2 is an **org-standard** internal framework
(not a per-service choice) — every microservice bootstraps via it.
Verified in code:

- **Underlying router**: built on `julienschmidt/httprouter` (lightweight,
  radix-tree route matching) — not Gin/Echo. Servus adds the "batteries"
  itself via a middleware stack.
- **`v2.Default()`'s middleware stack** (automatic for every service):
  panic recovery, gzip compression, pprof on a separate port (`:8089`),
  statsd metrics, distributed tracing, structured logging, context-
  cancellation propagation, and a **default 7-second per-request timeout**.
  FinSync's routes (`finsync.routes.go`) don't override this per-endpoint,
  so all endpoints inherit the 7s default.
- **Timeout mechanism nuance**: implemented via a goroutine + `select` —
  the handler runs in a goroutine; if the timeout fires first, the client
  gets a `503` immediately, but the handler's goroutine **is not actually
  killed** — it keeps running server-side unless the handler itself
  respects `ctx.Done()`. This creates a real race for write-heavy
  endpoints: the DB commit could complete a moment after the deadline
  check already returned a timeout response to the client.

**Follow-up: risk analysis grounded in the actual posting-batch handler**
(`finsync_create_posting_instruction_batch_async.handler.go`): traced
the code and found the synchronous API handler for posting batches
(`CreatePostingInstructionBatchAsync` -> `EnqueuePostingRequest`) only
validates the request and calls `RequestProducer.Produce` (a Kafka
produce call) — **no DB write happens in this synchronous path at all**.
The actual balance posting happens later in `HandleAsyncPostingConsumer`,
fully decoupled from the HTTP timeout window. This massively narrows the
"ambiguous commit after timeout" risk for this specific endpoint — it
doesn't apply to the ledger write itself, only (in principle) to the
Kafka produce call's own ack timing.

**Follow-up: can a client-timeout-triggered retry be deduplicated?**
`EnqueuePostingRequest` generates a **fresh UUID** for `batchID` via
`uuid.NewString()` on every call — so a retry after a timeout produces a
genuinely new, undeduplicatable batch at this layer. Verified this isn't
mitigated by `req.ClientBatchID` either: the ledger architecturally
**cannot** use it as a dedup key, because:
1. It has no way to know the client's *intent* — a client may
   legitimately reuse a `ClientBatchID` across genuinely different calls
   (e.g. a defer-approve-then-commit workflow).
2. More fundamentally, a ledger has no way to semantically distinguish
   "duplicate posting" from "two genuinely separate, identical-looking
   transfers between the same two accounts" — both look identical at
   the data level. Deduplication based on *business intent* cannot live
   in the ledger; it must be enforced upstream by the system initiating
   the transaction (which owns the idempotency key/context). The ledger
   only guarantees the idempotency it mechanically *can* detect — exact
   infra-level redelivery of the same message, via the unique constraint
   on `(account_id, txn_id)` covered in Q2 — a distinct concern from
   client-level retries after an ambiguous timeout.
   (Noted in passing: an `ErrBatchIDReused` sentinel exists in the
   codebase, but it's for an unrelated orphan-batch-ID archival check,
   not duplicate-posting detection.)

**Rating**: 4/5 (strong architectural reasoning once grounded in actual
code; correctly identified that idempotency/dedup is an upstream
business-layer responsibility the ledger deliberately doesn't own)
**Date**: 2026-11-11

---

### Q5: Rate limiter and circuit breaker — how does FinSync actually use them?

**A (refined, grounded by reading vendored Servus v2 source and the
`retryengine` package)**:

**Rate limiter**: Servus v2 provides `WithRateLimit(redisClient,
headerKey, maxLimit, duration)` as an opt-in per-endpoint decorator — a
**Redis-backed fixed-window counter** (`INCR` + `EXPIRE` pipelined, key =
`ratelimit_{operation}_{headerKey}_{windowID}` where
`windowID = now/windowSeconds`), rejecting with `429` once the count
exceeds the limit within that window. **FinSync doesn't use this
anywhere** — no rate limiting configured at the app level, in code or
config. Rationale: FinSync is not public-facing, it's last in the
microservice call chain (traffic already regulated/validated upstream),
so volumetric abuse protection isn't the primary threat model. Since
it's an opt-in framework decorator, enabling it later is a config/code
change, not a redesign.
(Side note, interview talking point: fixed-window counters have a known
edge-burst problem — up to 2x the limit can pass right at a window
boundary — unlike sliding-window or token-bucket algorithms.)

**Circuit breaker**: also not wired in at the FinSync app level (checked
code; no usage found). Instead, FinSync relies on a purpose-built
**`retryengine`** package for Kafka consumers:
- `RetryStrategy` has two modes: `BlockingWaitStrategy` (sleeps in the
  consumer thread, returns a retryable error so the message isn't
  committed) and `KafkaRepublishStrategy` (publishes to a separate retry
  topic and commits the original offset, so retries happen
  asynchronously without blocking the main partition).
- Config: `MaxRetries`, `InitialBackoffMs`/`MaxBackoffMs` (backoff),
  `TTLMs` for retry state, Redis-backed retry state storage.
- On exceeding `MaxRetries`, the message is published to a **DLQ**
  (`publishToDLQ`) if configured, rather than dropped or retried
  forever.

**Follow-up: is retry+DLQ "acting as" a circuit breaker/rate limiter?**
Initially proposed this framing; refined to: these are three genuinely
distinct resilience patterns solving different problems —
- *Retry+backoff+DLQ*: per-message **durability** (don't lose the
  message; eventually park it aside for separate handling).
- *Circuit breaker*: dependency **health** protection (stop sending
  *any* traffic, even brand-new messages, to a failing dependency during
  a cooldown window, to avoid wasting resources on calls known to fail).
- *Rate limiter*: caps **volume** regardless of downstream health.
If the DB were actually down, each new incoming Kafka message would
still make its first attempt (fail, back off, retry) rather than
short-circuiting immediately like a tripped breaker would — so retry+DLQ
does not substitute for a circuit breaker. (A circuit breaker may exist
at the RDS/connection-pool/proxy level per deploy config, which couldn't
be verified from this codebase — a separate, complementary mechanism if
it exists.)

**Follow-up: why is a circuit breaker less critical here than in a
synchronous service-to-service chain?** A circuit breaker mainly guards
against **thread/connection-pool exhaustion cascading upstream** — in a
synchronous chain, each caller blocks a thread waiting on a slow/failing
dependency, and enough pile-up can exhaust the *calling* service's own
resources (cascading failure). In FinSync, there's no synchronous caller
waiting — the HTTP handler already returned (enqueued to Kafka and
responded) before any DB work happens, so a struggling DB shows up as
**growing consumer lag**, not caller thread pile-up. Combined with a
bounded number of concurrent consumers, the blast radius of hammering a
failing dependency is naturally capped by consumer concurrency, not
caller pile-up — the exact failure mode circuit breakers exist to
prevent.

**Rating**: 4/5 (good instinct to connect retry/DLQ to resilience
patterns broadly; needed refinement to correctly separate retry/DLQ,
circuit breaker, and rate limiter as three distinct concerns rather than
substitutes for each other; strong final answer on why async/Kafka
architecture reduces circuit-breaker criticality)
**Date**: 2026-11-11

### Q6: RDS sizing — connection pooling, Multi-AZ vs read replicas, storage/IOPS, and resilience layering

**Grounded in**: `fin-sync/storage/repositories/transaction_manager.go` (`NewDBPool`),
`fin-sync/config_files/service-conf.json` (local), `backend-deploy/helm/fin-sync/{config.prd.json,values.prd.yaml}`
(prod config), `bersama-infra/stacks/backend/190-ledger-fin-sync/{rds.tf,prd.tfvars}` (Terraform).

**Real prod values found:**
```
instance_class    = db.m6g.xlarge (Graviton2, ~4 vCPU / 16GB RAM)
engine            = mysql 8.4.9
multi_az          = true
enable_replica    = false   (MYSQL_HOST_REPLICA points at the same host as MYSQL_HOST — no real replica)
storage_type      = gp3
allocated_storage = 500GB (max_allocated_storage = 5000GB, storage autoscaling)
provisioned_iops  = 12000
app pool          = maxOpen 50 / maxIdle 25 / connMaxLifetime 1800s, ×10 pods (minReplicas=maxReplicas=10, fixed)
masterCB/slaveCB  = timeoutInMs 5000 (prod; 1000 in local config)
HTTP timeout      = 7s (from Q4)
```

**Core architectural finding**: Multi-AZ (HA, synchronous standby, DNS-based failover on
primary death) and read replicas (async, eventually-consistent, for read-scaling) are
two *different* RDS features, easy to conflate. FinSync has Multi-AZ but deliberately
no read replica — a correct call for a ledger: reads like "account details" (rarely
changes) or "balance at a point-in-time snapshot" (not live) could safely use a
replica, but a *live pre-transaction balance check* cannot tolerate replica lag, so the
win is marginal until read volume genuinely grows. Standard RDS MySQL Multi-AZ is one
primary + one non-readable standby instance (not a distributed cluster like Aurora,
which replicates 6 ways across 3 AZs with a 4/6 write quorum — tolerates a full AZ loss
with zero data loss; a full *regional* outage is the remaining gap, covered only by
cross-region Global Database, not Multi-AZ).

**Connection pool math**: `10 pods × maxOpen 50 = 500` concurrent connections possible
from FinSync alone. RDS's default MySQL parameter-group formula is
`max_connections = DBInstanceClassMemory / 12,582,880` — for 16GB RAM, ~1,365
connections. The 12MB-per-connection figure is *not* per-connection idle cost (an idle
connection is far cheaper); it's a conservative worst-case reservation for session
buffers (`sort_buffer_size`, `join_buffer_size`, `tmp_table_size`, etc.) that could all
be allocated at once if every connection ran a heavy query simultaneously — a safety
ceiling, not a typical-case measurement. `minReplicas=maxReplicas=10` (fixed, no
autoscaling) exists specifically to keep this connection budget predictable — nothing
in the pool/RDS stack would stop an uncontrolled pod scale-out from exhausting
`max_connections`.

**Storage (gp3 vs gp2 vs io1/io2)**: gp3's key property is decoupling IOPS/throughput
from volume size, with **no burst-credit bucket** (unlike gp2's `3 IOPS/GB` baseline +
burst-credit model, which risks a hard performance cliff once credits deplete) — a flat
guaranteed baseline regardless of size, ideal for a sustained write-heavy ledger
workload. Concretely: FinSync's 500GB allocation would only earn `500 × 3 = 1,500`
baseline IOPS under gp2's coupling rule — to reach 12,000 IOPS on gp2 would require
provisioning ~4,000GB of storage never actually needed for data, just to unlock
performance. `io1`/`io2` exist for workloads needing a higher IOPS-per-GB ratio or
`io2`'s higher durability SLA than gp3 can economically provide — unnecessary here
since 12,000 is well within gp3's range.

**IOPS vs instance bandwidth (two independent ceilings)**: the volume's IOPS ceiling
(an operation-count limit) and the instance's EBS bandwidth ceiling (a byte-throughput
limit, since EBS is network-attached, not local disk) measure different units and must
be converted to compare: `required throughput = IOPS × avg I/O size` (e.g. ~16KB
InnoDB pages). Real achievable IOPS = whichever ceiling converts lower — `min` after
unit conversion, not a direct min of two same-unit numbers.

**Resilience layering (three distinct mechanisms, not redundant)**:
- App-level circuit breaker (`masterCircuitBreaker`/`slaveCircuitBreaker`,
  `timeoutInMs: 5000` in prod) protects the *caller* from a DB that's already
  struggling (slow/erroring calls) — short-lived, partial degradation, reacts in
  milliseconds, scoped to this app's calls only.
- Multi-AZ protects against total instance death — reacts in ~1-2min, affects every
  consumer of the DB tier, not just this app.
- These sit at different layers/time-scales; neither substitutes for the other.
- Timeout budget nesting: DB circuit breaker (5s) must be strictly less than the HTTP
  handler timeout (7s) — the 2s remaining buffer covers parsing/business
  logic/serialization, but is *not* enough room for an in-request retry of the DB call
  itself (a single DB call near its 5s ceiling would consume nearly the whole budget),
  which is why retries live outside the request lifecycle (async, per Q4) rather than
  as an inline retry-and-respond.
- Getting the nesting backwards (inner ≥ outer) would mean the DB call alone could
  consume the entire HTTP timeout budget, guaranteeing a 503 on any merely-slow (not
  even failed) DB call, with the handler goroutine still orphaned underneath (per Q4's
  timeout-middleware finding).

**Follow-up (Multi-AZ failover mechanics)**: on primary failure, RDS promotes the
standby and updates the endpoint's DNS CNAME. In-flight queries on existing
connections fail fast with a network-level error (connection reset/broken pipe) —
a **retryable transient error**, not a business-rule rejection. `ConnMaxLifetime=30min`
exists as a safety net for *idle* pooled connections that wouldn't otherwise detect
anything changed (no query ran on them to surface the error) — bounds how long a
"zombie" connection pointing at a dead backend can linger. The real risk isn't the
error itself; it's retrying a write without knowing whether it already committed on
the old primary microseconds before failover — the same duplicate-posting uncertainty
as the Q4 timeout discussion, just a different trigger.

**Rating**: 3/5 (strong architectural reasoning throughout — correctly reasoned about
Multi-AZ vs replica tradeoffs, connection-pool math, gp3's burst-credit advantage,
resilience-layering distinctions, and timeout nesting; several terminology precision
gaps flagged for drilling: "volume" vs "instance", "cluster" vs "instance" language for
standard RDS Multi-AZ, and IOPS-vs-bandwidth unit conversion)
**Date**: 2026-11-12

### Q7: Goroutine-per-request mechanics, context propagation, and choke points/failure propagation under sustained load

**Grounded in**: `vendor/.../servus/v2/timeout.go` (re-examined).

**Goroutine layering (two distinct layers, easy to conflate)**:
- Layer 1: Go's stdlib `net/http` already runs every incoming request in its own
  goroutine — baseline behavior for any Go HTTP server, not Servus-specific.
- Layer 2: Servus's timeout middleware spawns an *additional* child goroutine to run
  the handler chain (`go func() { resp, err := next(ctxWithTimeout, req); ... }()`),
  so the outer (Layer-1) goroutine can `select` between the handler finishing and the
  timeout context firing, returning a 503 immediately without waiting for the handler.

**No explicit "goroutine limit" exists** — goroutines are cheap and Go has no built-in
cap; `GOMAXPROCS` only limits parallel CPU scheduling, not goroutine count. The real
ceiling for FinSync specifically is the **pod's memory limit**
(`resources.limits.memory: 256Mi` from `values.prd.yaml`, matched by the request — no
slack). Failure chain: slow DB → timeout fires → child goroutine from Layer 2 keeps
running past the point the client got a 503 → if sustained, accumulating goroutine
memory → pod hits 256Mi → Kubernetes OOMKills it → with `minReplicas=maxReplicas=10`
fixed (no autoscaling cushion), a restart just loses that pod's in-flight capacity
momentarily.

**Correction (important, raised by direct observation, not theory)**: initially
over-generalized the "orphaned goroutine runs forever" framing as if automatic for
FinSync. Corrected: this risk is *conditional* — it only materializes for operations
that don't honor `ctx.Done()` (raw CPU-bound loops, non-context-aware SDK calls,
unguarded `time.Sleep`). FinSync's actual DB-call path uses `database/sql`'s
context-aware `QueryContext`/`ExecContext`, which **does** watch `ctx.Done()` and
aborts promptly on cancellation — confirmed empirically by observed
`context.Canceled`/`context.DeadlineExceeded` errors surfacing from the DB layer in
practice. So the Layer-2 child goroutine in FinSync's real DB-call path doesn't run
indefinitely; it runs for a short additional window until the driver notices
cancellation and unwinds, not "forever."

**Capstone: choke points and failure propagation under sustained request volume**
(full request journey, stage by stage):
1. **HTTP ingress (sync path)**: pod `cpu: 400m` limit × 10 fixed pods, no app-level
   rate limiter (Q5). Handler itself is cheap (validate + Kafka `Produce()`, no sync
   DB write — Q4), so this stage degrades as latency, not hard failure — **except**
   the Kafka `Produce()` call itself, which is the one place sustained overload could
   propagate synchronously back to the HTTP client if the producer/broker backs up.
2. **Kafka topic → consumers — the architectural firewall**: because the write path
   is async, DB-side struggle does **not** propagate to HTTP clients in real time;
   clients keep getting fast 2xx responses as long as Kafka itself is healthy. The
   visible symptom is **growing consumer lag**, bounded by consumer concurrency
   (Q5's finding), not caller thread pile-up.
3. **Hot-key serialization (ties to Q1)**: FinSync serializes writes per account to
   prevent double-processing races. This is an inherent sequential bottleneck that
   **horizontal scaling cannot relieve** — a single account with disproportionate
   transaction volume bottlenecks regardless of consumer/pod/DB-connection count. A
   design invariant trading throughput for correctness, not an infra limit.
4. **DB layer (Q6)**: connection pool at 500/~1,365 used — headroom, but a secondary
   surge (retries, other services) eats into it. If DB latency exceeds the circuit
   breaker's threshold (`masterCB timeoutInMs: 5000`, Hystrix-style error%/volume%
   trip conditions), it trips and **fails fast** rather than letting calls queue
   indefinitely — without this, a slow DB could hold all 500 connections hostage on
   hung calls, turning a *localized* slowdown into *total* pool exhaustion affecting
   even unrelated, non-hot-key writes.
5. **Containment — retry + DLQ (Q5)**: on failure, `retryengine` retries with
   backoff; once `MaxRetries` is exhausted, the message goes to a DLQ. With
   `KafkaRepublishStrategy`, the original offset is committed and the message
   republished to a retry topic — the partition keeps moving instead of stalling
   behind one bad/slow message. (`BlockingWaitStrategy` would instead sleep the
   consumer in-place without committing, amplifying the choke point by stalling the
   whole pipeline on each retry wait — a real tradeoff between the two strategies
   worth naming explicitly.)

**One-sentence compression**: sustained overload doesn't cascade to clients because
the write path is async — it shows up as consumer lag, contained first by per-account
serialization (which can itself become the real bottleneck on a hot key), then by the
DB circuit breaker (prevents connection-pool exhaustion from a slow DB), then by
retry+DLQ (prevents one bad message from blocking a whole partition).

**Rating**: 5/5 (accepted as-is — capstone synthesis across Q1, Q4, Q5, Q6; user's
own correction on context-propagation was the most valuable contribution this round,
replacing an overstated generic Go risk with an empirically-grounded, more precise
understanding)
**Date**: 2026-11-12

### Q8: Observability — how does FinSync actually emit metrics/logs? (StatsD emitters vs the real tracer/telemetry library)

**Grounded in**: `fin-sync/storage/metrics/*.go` (emitter layer), `fin-sync/server/serve.go`
(`registerMetricsClient`, `tracer.pib`/`tracer.account` wiring),
`vendor/.../ledger/tracer/flow_tracer.go`, `vendor/.../ledger/telemetry/telemetry.go`,
`vendor/.../ledger/telemetry/statsdlogger/event_flow_metrics.go`,
`vendor/.../dakota/servus/v2/application.go` (`GetStatsD`),
`backend-deploy/helm/fin-sync/values.prd.yaml` (`statsdExporter` block).

**Important correction — initial answer was wrong about which pipeline is live.**
Originally presented the `storage/metrics` emitter layer (`UsecaseEmitter`,
`GRPCEmitter`, `ProducerEmitter`, `ConsumerEmitter`, `RepositoryEmitter`, all wrapping
a shared `Emitter`/`statsd.Client`) as FinSync's active metrics path. **This is
vestigial/dead code**: `registerMetricsClient()` in `serve.go` hardcodes
```go
mustRegisterIfAbsent(app, "metrics.Client", func() interface{} {
    return statsd.NewNoop()
})
```
— every `Duration`/`Count`/`Gauge` call through this emitter layer is silently
discarded, even though the emitters themselves are real code wired into real
usecases/handlers/repositories. Flagged directly by the user, who correctly identified
this from working in the codebase rather than from reading it fresh.

**The actual live observability path — a `tracer`/`telemetry` library, used
pervasively (40+ files across usecases, handlers, schedulers)**:
```go
// serve.go — real wiring, one tracer instance per business flow
mustRegisterIfAbsent(app, "tracer.pib", func() interface{} {
    return ledgertracer.NewLogTracer("fin-sync-tracer", ledgertracer.FlowPIB, app.GetStatsD())
})
```
`app.GetStatsD()` is Servus's own framework-managed statsd client (`application.go`) —
genuinely live, not a noop. Injected into usecases via DI:
```go
Tracer tracer.ITracer `inject:"tracer.pib"`
...
tags := tracer.SpanTags{}
tags[tracer.TagError] = err.Error()
tags[tracer.TagErrorType] = tracer.ErrTypeTransient   // vs ErrTypeLogic
tags[tracer.TagTrackingID] = trackingID
tags[tracer.TagBatchID] = dtoReq.BatchID
```

**Key structural detail — one `Record()` call fans out to two emitters at once**:
```go
telemetry.New(flowName,
    telemetry.WithTracer(serviceName),                       // structured log emitter
    telemetry.WithStatsdMetrics(statsdClient, serviceName),  // real statsd metric emitter
)
```
Every traced "block" in business logic (via `FlushTrace(ctx, block, tags, startTime)`)
produces a structured log line AND a statsd metric from one call site — tighter
log/metric coupling than the generic per-layer emitter pattern initially described.

**Dedicated event-flow metrics for streaming/retry/DLQ
(`statsdlogger/event_flow_metrics.go`)** — directly relevant to Q5/Q7's retry+DLQ
discussion, with named semantic outcomes (far more precise than the dead emitter
layer's generic `retry_count`/`dlq_sent_count`):
```go
OutcomeSuccess, OutcomeRetrying, OutcomeMaxRetriesExceeded, OutcomeNonRetryableError
DLQOutcomePublished, DLQOutcomeNoProducer, DLQOutcomeNoPayload, DLQOutcomePublishFailed
```
plus stream latency, retry attempt count, and duplicate-detection tags.

**StatsD → Prometheus bridge (this part of the original answer held up)**:
```
statsdExporter: udpPort 9125, tcpPort 9125
mappingConfig: defaults: { observer_type: histogram }
mappingConfigEnv mappings: [{ match: "gostatsd.klient.circuit.*", action: drop }, ...]
enableCloudwatchRelay: true
```
StatsD is fire-and-forget UDP (app doesn't block on acks); a `statsd_exporter` sidecar
receives it and re-exposes Prometheus-scrapeable metrics, translating names/tags per
the mapping config. `observer_type: histogram` as default means StatsD timers become
Prometheus histograms (percentile queries in Grafana, not just averages). The mapping
config explicitly drops a library's internal circuit-breaker chatter (cardinality/cost
control). Metrics are also dual-shipped to CloudWatch in parallel.

**Honest limitation (unchanged)**: actual Grafana dashboards/alert rules are not in
this repo — likely centrally managed elsewhere.

**Follow-up (why fan out one `Record()` call to both a log line AND a metric
instead of separate instrumentation calls)**: user's hypothesis (initially framed as
"just my imagination") was confirmed verbatim against the actual code. The metric
path's data structure deliberately excludes dynamic/high-cardinality fields:
```go
// SpanSinkData is what every span reports; flow-specific metrics live in spanMetrics.
type SpanSinkData struct {
	FlowName    string
	TracerBlock string
	DurationMs  float64
	ErrorType   string
}
```
No `TrackingID`/`BatchID` field exists here — a **type-level cardinality guardrail**,
not just convention. The full `tags map[string]string` (which does contain
`TagTrackingID`/`TagBatchID`) only flows to the **log emitter**
(`tracerLogEmitter.Emit`/`FlushTrace`, unfiltered) for OpenSearch-style point lookup
and correlation (e.g. finding the slowest PIB batches); the **metric emitter**
(`StatsdMetricsLogger.LogMetrics`) reduces everything to this narrow fixed-field
struct before ever touching a statsd tag, so a dynamic ID cannot leak into a metric
tag even by accident — there's no field to put it in. Same underlying event, two
different dimensional needs (point-instance lookup vs bounded-cardinality trend
aggregation), enforced structurally by one shared call site rather than by convention.

**Follow-up (why tag errors with `TagErrorType` — Transient vs Logic — instead of a
generic error flag)**: user's hypothesis (proportionality between transient errors and
retry/DLQ metrics; logic errors need immediate attention) confirmed verbatim against
the actual constant definitions:
```go
ErrTypeTransient = "transient" // db, kafka, outbound api — typically retryable
ErrTypeLogic     = "logic"     // validation, wrong status, not found — non-retryable
```
Dashboards can correlate `transient_error_rate` with `retry_count`/`max_retries_count`
to confirm the retry mechanism is absorbing failures as designed (if transient errors
spike without a matching retry response, the retry wiring itself is broken); logic
errors are a code/data correctness problem retrying can never fix, deserving immediate
paging rather than being absorbed silently. Without this split, a single generic
"error rate" metric would conflate self-healing noise with real bugs.

**Follow-up (why `observer_type: histogram` default, not gauge or summary)**: a gauge
is semantically wrong (single replaceable "current value," no mechanism to retain a
distribution of many per-second observations). Summary vs histogram is about
**cross-instance aggregability**, not "specificity" — a summary computes quantiles
client-side per pod, and precomputed quantiles from multiple instances cannot be
mathematically combined (no way to average pod A's p99 and pod B's p99 into an
accurate service-wide p99). A histogram reports raw bucket counts per instance, which
Prometheus can sum across all instances server-side and then compute one accurate
cluster-wide percentile via `histogram_quantile()`. Concretely for FinSync
(`minReplicas=maxReplicas=10` from Q6): a summary would give 10 separate,
non-combinable p99s; a histogram gives one true service-wide p99 across all 10 pods —
almost always the number that actually matters on a dashboard.

**Rating**: 4/5 (strong independent reasoning on all three follow-ups, each
self-described as "imagination"/hypothesis but verified to match the actual code
almost exactly — log/metric dimensional separation, cardinality-guardrail-by-
construction, transient/logic error classification tied to retry proportionality, and
histogram's cross-instance aggregability advantage over summary)
**Date**: 2026-11-12

### Q9: InnoDB buffer pool and redo log — how does DB caching actually relate to RDS IOPS, and what happens under high write load?

**Context**: originally asked as "cache IOPS" — initially misread as a Redis/ElastiCache
question (dead end: Redis in FinSync is `cache.t3.small`, Multi-AZ, used only for a
`RelayLock` (SetNX+TTL distributed lock) and `RetryStateStore` for async
posting/archival/balance-update consumers — **not** a read-through cache for DB rows,
so there is no "cache reduces RDS IOPS" relationship via Redis at all). The real
question was about the InnoDB **buffer pool** and its relationship to the RDS storage
IOPS discussed in Q6.

**Real config check**: `bersama-infra/.../190-ledger-fin-sync/prd.tfvars` sets no
`rds_extra_parameter_group` — FinSync runs on AWS's **default** MySQL 8.4 family
parameter group, with no custom buffer-pool or flush tuning.

**Buffer pool ↔ IOPS relationship**: `innodb_buffer_pool` is an in-memory cache of
data/index pages sitting between MySQL and the gp3 volume. Every page not found there
is a physical disk read, consuming IOPS from the 12,000 provisioned budget (Q6). So
buffer pool sizing is a lever on how much of that IOPS budget reads vs writes
(redo log flush) consume.

**Default sizing** (unmodified, so AWS's family-default formula applies):
`innodb_buffer_pool_size = {DBInstanceClassMemory*3/4}` → for `db.m6g.xlarge` (16GiB
RAM) ≈ 12GB buffer pool, leaving ~4GB for OS + per-connection buffers
(`sort_buffer_size`/`join_buffer_size` × however many of the 500 potential app-side
connections are active).

**The gotcha**: MySQL's default `innodb_io_capacity=200` (HDD-era default,
`innodb_io_capacity_max`~2000) throttles how aggressively InnoDB flushes dirty pages,
regardless of the volume having 12,000 IOPS available — FinSync is likely leaving
most of its provisioned IOPS unused during write-heavy flush periods, since nothing
overrides this default.

**High-load causal chain** (the actual failure mode):
1. Write burst → dirty pages accumulate in the 12GB buffer pool faster than
   `innodb_io_capacity=200` can flush them to gp3.
2. Dirty pages are only reclaimable once flushed, so **checkpoint age**
   (`write_head_LSN − checkpoint_LSN`) grows. **LSN** = Log Sequence Number, a
   monotonically increasing byte-offset identifying every redo log entry.
3. The redo log is a **fixed-size ring** (e.g. ~4GB across a few chained log files).
   Space below checkpoint LSN is safe to overwrite (already durable in the real data
   files); space above it is the *only* durable copy of not-yet-flushed changes —
   overwriting it on wrap-around would mean losing crash-recovery data permanently.
4. If flushing can't keep up, checkpoint LSN barely advances while the write head
   races forward — checkpoint age approaches the ring's full capacity, leaving no
   safe space left to log new changes.
5. InnoDB is forced into **synchronous "furious flushing"**: it stops accepting new
   writes and forcibly flushes the oldest dirty pages right now, just to advance
   checkpoint LSN and free ring space.
6. This is **instance-wide, not per-row**: there is one shared redo log stream for
   the whole instance; space can only be reclaimed from the oldest end regardless of
   which table/row a waiting transaction touches. Even an unrelated "quiet" row's
   transaction stalls, because the shared ring itself is full.
7. Simultaneously, a larger active working set under high concurrency increases
   buffer-pool read misses, and those reads **compete for the same 12,000 IOPS
   ceiling** as the flush writes — the busier the system, the sooner step 4–5 is
   triggered. It's a feedback loop, not two independent effects.
8. Net effect: a sudden, global latency spike (not a graceful degradation) → trips
   the 5s DB circuit breaker from Q6 → propagates per the Q7 failure chain.

**Redo log purpose (WAL)**: append-only sequential log recording every modification
*before* it's applied to the real data page. Lets a transaction commit durably (log
flushed) without waiting for the slower random-I/O page write — the page is flushed
to its real location later, asynchronously. On crash, InnoDB replays the redo log
from the last checkpoint to reconstruct state.

**Operationally relevant points at a non-DBA staff/principal level**:
- **Cold buffer pool after Multi-AZ failover** — ties directly to Q6: the failover
  itself (DNS flip) is fast, but the new primary's buffer pool is empty, causing a
  latency cliff until it rewarms from real traffic. RDS supports
  `innodb_buffer_pool_dump_at_shutdown`/`load_at_startup` to mitigate this —
  worth knowing it exists, not configuring it personally.
- **Buffer pool hit ratio** (`1 − Innodb_buffer_pool_reads / Innodb_buffer_pool_read_requests`)
  is the one metric worth watching as an early warning before a flush storm.
- **Long-running/open transactions** pin their touched pages as dirty and block
  checkpoint LSN from advancing — an app-level discipline issue (commit promptly),
  not a DB tuning problem.
- **The actionable fix**, if ever paged for this: raising `innodb_io_capacity`/
  `innodb_io_capacity_max` closer to the actual provisioned IOPS (12,000) — a
  one-line parameter-group change, though in practice handed to a DBA/platform team.
- **Interview framing**: the causal chain (write burst → dirty page pileup →
  checkpoint can't advance → log fills → forced flush stall → latency spike → trips
  circuit breaker) is the signal to reason through; LSN/checkpoint internals
  trivia is not what's being tested.

**Rating**: 5/5 (correctly self-corrected the initial Redis/ElastiCache misdirection
back to the real buffer-pool question; asked precise clarifying questions at each
step — "what is a redo log," "what does LSN stand for," the ring/wrap-around
mechanics — until the causal chain was fully internalized, then confirmed
understanding cleanly)
**Date**: 2026-11-13

### Q10: Kafka provisioning — outbox/relay pattern, the Redis-locked single scanner, partitioning rationale, and the real throughput bottleneck

**Real config grounding**:
- Shared backend MSK cluster (`28-msk-backend`, not dedicated to FinSync): 6 brokers,
  `kafka.m7g.xlarge`, 5TB EBS each, replication factor 3 on all topics.
- Topics (`103-msk-topics/prd.tfvars`): `prd-finsync-async-posting-request` (+`-retry`,
  +`-dlq`, 10 partitions), `prd-finsync-async-posting-result` (15 partitions),
  `prd-finsync-balance-update-outbox` (+dlq), `prd-finsync-batch-balance-update-outbox`
  (+dlq), plus scheme/account-creation topics. All 7-day retention (604800000ms).

**The actual pattern** (`relay_producer_usecase.go` / `batch_relay_producer_usecase.go`):
A balance update is written to a DB table (`LedgerBalanceUpdateRelay`) in the *same*
transaction as the business write (transactional outbox, not CDC/Debezium). A separate
scanner — guarded by a Redis distributed lock so only one instance runs at a time —
polls pending rows, sorts by `id ASC`, groups by account (batch version: by
`accountID:balancePartition`), and produces to Kafka. If `Produce()` fails mid-group,
the loop stops for that group (doesn't skip ahead) so ordering is preserved on retry.
Entries exceeding `maxRetries` are marked `FAILED` in DB (ops/alerting concern, not a
code-correctness one).

Separately, `posting-request`/`posting-result` topics are produced **inline per request**
from `AsyncPostingUseCase` (concurrent, many in-flight requests) — a different producer
profile from the single locked scanner used for the balance-update-outbox topics.

**Socratic discussion covered**:
1. **Why DB-first, Kafka-async** instead of producing directly in the request path —
   correctly identified the dual-write problem (DB-write-then-Kafka-fail vs
   Kafka-publish-then-DB-fail, either way inconsistent/hard to recover from).
2. **Which failure mode the outbox eliminates vs leaves possible** — correctly
   distinguished: "event published, no DB record" is now structurally impossible
   (publish only happens from an already-committed row); "DB record exists, relay
   never succeeds" remains possible, handled by bounded retries → `FAILED` state.
3. **Why a single locked scanner instead of sharding for parallel publishers** —
   correctly reasoned the lock keeps the scheduler trivially simple vs. the
   complexity of account-aware DB sharding across parallel scanners.
4. **What breaks without the lock** — correctly identified duplicate-publish risk,
   absorbed by idempotent consumers (no duplicate balance updates, just wasted
   processing) — but initially framed this as a throughput concern only. Follow-up
   sharpened it: the code comment on `sortEntriesByID` states ordering is a
   *business requirement*; two unlocked instances racing on the same account's
   entries can interleave produces onto the same partition in a different order
   than either instance's own `id ASC` sort — the lock is ordering-critical, not
   just a throughput/simplicity choice.
5. **Partition count rationale (10 vs 15) given a single-threaded producer** —
   initially conflated with the posting-result topic, correctly self-corrected:
   `publishStreamingResult` is produced inline/concurrently per request (not via
   the locked scanner), so that topic's partitions genuinely parallelize
   producer throughput, unlike the outbox topics. For the outbox topics
   specifically, correctly reasoned partitioning (by account ID) is a
   **consumer-side QoS isolation mechanism** — a hot account backing up its
   partition doesn't starve other accounts' consumers/lag.
6. **The real relay-pipeline throughput ceiling** — identified that it's
   independent of Kafka/MSK sizing entirely: `batchSize` (rows fetched per scan)
   and the scan invocation frequency are the two levers; Kafka itself is nowhere
   close to being the bottleneck for this pipeline.

**Rating**: 3/5 (solid grounded reasoning throughout; needed two redirects — the
ordering-vs-throughput framing on the lock, and the posting-result vs outbox
producer-profile distinction — before landing cleanly on each)
**Date**: 2026-11-18

### Q11: RelayLock — the non-atomic GET/DEL release race, and the async-replication failure window

**Real config grounding**: single ElastiCache Redis 6.2 (`cache.t3.small`), 1 shard,
1 replica, Multi-AZ enabled (`190-ledger-fin-sync/redis.tf`, `prd.tfvars`). Used for
`RelayLock` (`storage/redis/relay_lock.go`) — the distributed mutex gating the
single-active Kafka scanner from Q10.

**Real bug found and discussed**: `RelayLock.Release()` does a `GetString` (check
ownership) followed by a separate `Delete` call — two distinct Redis round trips,
not one atomic operation:
```go
currentValue, _ := rl.client.GetString(ctx, rl.lockKey)
if currentValue != rl.lockValue { return error }
_, _ = rl.client.Delete(ctx, rl.lockKey)
```
Traced the exact failure timeline: Instance A's TTL expires right after its
`GetString` check passes but before its `Delete` runs. Instance B's `SetNX`
succeeds in that gap, legitimately acquiring the lock with a new value. A's
`Delete` — unconditional on the key, not re-verified against the value at delete
time — wipes out **B's legitimate lock**, not a stale leftover. The key is now
gone entirely, so a third instance C can freely acquire it while B still believes
it's the sole holder. Correctly identified the fix: a single atomic Lua script
(`EVAL`) doing a conditional `GET == value → DEL` server-side, since Redis
guarantees script execution is atomic — no other command can interleave mid-script.
(This is the documented-correct pattern from Redis's own distributed-lock docs.)

**Second, deeper layer — replication-lag race**: even with the Lua-script fix,
traced a failure mode inherent to any primary+replica Redis topology (which FinSync
actually has: 1 primary + 1 replica, Multi-AZ): Instance A's `SetNX` succeeds on the
primary; before that write replicates to the replica, the primary crashes and
failover promotes the replica (which never received the key) to new primary.
Instance B's subsequent `SetNX` against the new primary succeeds cleanly — the
"lock" was silently lost. Clarified the precise mechanism after an initial answer
conflated persistence (AOF/RDB — survives a node's own restart) with replication
(copying to other nodes, which is **asynchronous by default** in Redis — the
primary acks the client before confirming replica receipt). This is exactly why
the real Redlock algorithm requires independent majority acquisition across N
(typically 5) separate Redis masters rather than trusting a single primary+replica
pair — to survive any one node's failure without this exact gap.

**Rating**: 3/5 (correctly reasoned the general shape of both failure modes
independently, but needed precision-sharpening on both: the exact mechanism of
who's lock gets deleted in the GET/DEL race, and the persistence-vs-replication
distinction in the failover race)
**Date**: 2026-11-18

### Q12: Redlock algorithm, the Kleppmann/antirez controversy, and whether FinSync's lock-failure mode actually needs a fencing token

**Taught (breadth topic, extended beyond FinSync's actual single-node Redis usage
at the user's explicit request)**:
- Redlock: acquire `SET NX PX <ttl>` across N (typically 5) independent Redis
  masters; lock considered held only on majority quorum acquired within less
  than the TTL — designed to survive individual node failure without the
  single-primary replication-lag gap from Q11.
- The 2016 controversy (Kleppmann vs. antirez): (1) clock-dependence — Redlock's
  safety assumes bounded clock drift and bounded client-side pauses (GC,
  hypervisor pause); a long pause can let a client believe it still holds a
  lock whose TTL already expired. (2) No fencing token — even with perfect
  clocks, Redlock provides no monotonically increasing token the *protected
  resource* can use to reject a stale lock-holder's write; general distributed
  locks need this, not just Redis-specific ones. antirez's rebuttal: Redlock
  was never meant to defend against unbounded process pauses, and called the
  clock-drift risk smaller in practice than critics implied.

**Applied to FinSync specifically**: asked whether `RelayLock`'s actual failure
mode (Q11's replication-lag race) needs a fencing token to be safe. Correctly
reasoned from Q10's idempotent-consumer conclusion that duplicate publishes
don't corrupt balances, but initially missed that genuine *ordering* violation
(not just duplication) could still matter if balance realization is delta-based
— the code's own `sortEntriesByID` comment calls ordering a business
requirement. Then independently produced a strong, previously-undiscussed
mitigating insight: because the batch producer builds **one proto message with
the full ordered entry list** per produce call (not individually streamed
events), a duplicate batch from a racing second instance reading the *same*
pending snapshot would contain identical entries in identical internal order —
so the realistic failure mode is whole-batch duplication (safe, absorbed by
idempotent consumers), not interleaved individual-event reordering (which
would be genuinely dangerous). Caveated this holds cleanly only when both
racing instances read the same snapshot — a narrower edge case exists if one
instance's DB-status-update lands before the other's stale fetch, but that
window is much tighter than the common case.

**Conclusion**: FinSync doesn't have a fencing token and gets away with it
because (a) duplicates are idempotency-absorbed and (b) the batch-as-one-
ordered-blob design limits the failure mode to whole-batch duplication rather
than fine-grained reordering — a real, if somewhat fortunate, risk-based
tradeoff rather than a designed-in guarantee.

**Rating**: 3/5 (self-assessed: "honest gaps in Redis understanding, haven't
gone in depth on Redis usage" — good reasoning when walked through concretely,
but breadth-topic recall (Redlock mechanics, the controversy itself) was
new material, not something to expect first-principles derivation on)
**Date**: 2026-11-18

### Q13: Day 1 fundamentals completion — consistency models, replication strategies, partitioning/sharding strategies

**Context**: closes out Day 1 (`prep_plan.md`), which was left partially covered
after Q1/Q2 (CAP/PACELC, outbox pattern). Pure fundamentals, taught generally
then grounded against FinSync's own architecture already established in Q1-Q12.

**Consistency models taught**: linearizability (strong — every op takes effect
at one instant, globally visible immediately), sequential consistency (single
agreed global order for *all* ops, not necessarily real-time order), causal
consistency (causally-related ops ordered, concurrent/unrelated ops have no
ordering guarantee), eventual consistency (no ordering guarantee at all,
converges given enough time). Applied to FinSync: initial answer guessed
sequential consistency for the overall ledger; corrected via a concrete
counter-example (Account A's and Account B's unrelated events have **zero**
inter-account ordering guarantee, which violates sequential consistency's
single-global-order requirement) to the right answer: **causal consistency**,
partitioned by account ID — ordering preserved only within a causally-related
scope (same account/same Kafka partition), none across independent accounts.
This is exactly what Kafka's partition model gives for free.

**Replication strategies taught**: sync vs async (latency/durability tradeoff
— async risks losing acknowledged-but-unreplicated writes on leader crash,
exactly Q11's replication-lag gap); leader-follower (FinSync's RDS Multi-AZ:
one synchronous, non-readable standby) vs multi-leader (multi-region writes,
needs conflict resolution — LWW/vector clocks/app merge) vs leaderless/quorum
(Dynamo-style, `W+R>N` read-your-writes guarantee). Correctly reasoned that a
genuine read-replica (distinct from the HA standby) would be async, trading
replica lag for avoiding a per-write synchronous latency tax on a write-heavy
ledger workload — independently arrived at the right tradeoff without
prompting.

**Partitioning strategies taught**: hash-based (even distribution, no range
queries, consistent-hashing rebalance cost) vs range-based (efficient range
scans, hot-spot risk from monotonic/sequential keys) vs directory-based
(flexible, but the directory itself becomes a bottleneck/SPOF). Correctly
identified FinSync's `account_id`-based Kafka partitioning as hash-based, and
correctly derived the real risk unprompted: an unrelated cold account sharing
a partition with a hot account suffers **head-of-line blocking** — a single
partition is consumed strictly in order by one consumer, so the cold
account's unrelated message queues up behind the hot account's backlog, with
no way to predict or control that co-location under pure hashing (versus
directory-based partitioning, which could deliberately isolate known hot
keys).

**Day 1 status**: ✅ complete (Q1, Q2 + this session's consistency/replication/
partitioning fundamentals).

**Rating**: 4/5 (only one real correction needed — sequential vs causal
consistency — everything else, including both unprompted tradeoff
derivations, was reasoned correctly on the first pass)
**Date**: 2026-11-19

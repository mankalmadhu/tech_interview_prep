# Payments / Idempotency / Saga vs 2PC — Deep Dive

Interview prep for distributed-transaction patterns across multiple
services (as opposed to FinSync's single-service ledger consistency,
which is a related but distinct problem — see `finsync_deep_dive.md`).

Scenario used throughout: **checkout flow** — reserve inventory → charge
payment → create shipment — across 3 separate microservices, each with
its own database.

---

## Q1: Why not just use a traditional 2PC (two-phase commit) distributed
transaction across the 3 services?

**A (refined)**: 2PC (via XA transactions) is technically possible — a
coordinator tells each participant to `PREPARE` (locks + stages its
change), and only after all confirm ready does it send `COMMIT`. The real
problems:

1. **Blocking**: between `PREPARE` and `COMMIT`, every participant holds
   its locks. If the coordinator or network hiccups, participants are
   stuck "in doubt," unable to serve other requests.
2. **Heterogeneity**: a payment step likely calls a third-party gateway
   (Stripe, a bank API) — not a database you control, and it doesn't
   speak the XA/2PC protocol at all.

**Saga pattern instead**: each step commits **locally and immediately**
(no held locks across services). Failures are handled via **compensating
transactions** — not a literal rollback (data may already be visible/used
elsewhere), but a new transaction that semantically undoes the effect
(e.g., "refund" instead of "un-charge").

---

## Q2: Choreography vs orchestration — real examples from core banking

**A**: Both patterns observed in production:

- **Orchestration** — account lifecycle (creation, closure, dormancy)
  across account service (fronting), deposit core (core banking wrapper),
  and Thought Machine (core banking system). The account service
  explicitly drives each step; if the workflow gets stuck, it reruns
  from the beginning, with built-in logic to undo the effect of the
  last stuck step.
- **Choreography** — dormancy correction across onboarding → core
  banking → payments. Onboarding fixes its data, publishes an event,
  and moves on ("fire and forget") — no central service waits on
  responses or tracks the full chain; core banking and payments each
  independently react to events relevant to them.

**Detecting silent failure in choreography** (no central coordinator
watching): a **reconciliation job** — a data-lake view rebuilt once every
24 hours from all systems. If a previously-stuck dormant account is now
correctly resolved in every system, it drops off the dormancy list;
otherwise it reruns next day. The view also tracks how many consecutive
days an account has been stuck, triggering an alert past a threshold —
a standard pattern for choreography's blind spots (also commonly paired
with dead-letter queues for faster detection).

**Idempotent consumers** (safe retries of any Saga step, including
compensations): same mechanism already used in FinSync — a durable
record of processed txn IDs (e.g., unique constraint on
`(account_id, txn_id)` in one atomic transaction) so duplicate delivery
is rejected/no-ops rather than double-applying an effect.

---

## Q3 (follow-ups): isolation gap, compensation failure, non-reversible
steps, stuck Sagas

**3a. Isolation gap / "semantic lock" problem**: inventory is reserved
(committed locally, visible to everyone) *before* payment is even
attempted. If payment then fails, there's a window where another
customer could see "0 available" even though the item was never sold.

- **Mitigation**: a three-state inventory model (`available` → `reserved`
  with TTL → `sold`/`released`), with the reservation + `reserved_until`
  timestamp in the DB, released via a scheduled sweep job or **lazy
  expiration** on read (don't rely solely on a background job; Redis TTL
  alone is risky unless persistence is tuned for it).
- **Race condition**: what if the timeout-release job fires at the same
  moment payment succeeds and tries to confirm the reservation? Avoid
  via the **same single-writer-per-key pattern as FinSync** — partition
  "release-on-timeout" and "confirm-on-payment" events by item/SKU ID,
  so both operations for the same unit are strictly serialized through
  one consumer, eliminating the race rather than needing optimistic
  locking/compare-and-swap.

**3b. Compensation failure**: if the compensating transaction itself
fails (e.g., a refund API is down) — treat the compensation as its own
durable async workflow (queue, retries, dead-letter), with max-retries
escalating to a support-team alert for manual action (e.g., manual
refund). The compensating action must itself be **idempotent** (retries
could fire it multiple times), and the Saga's state should be visible as
"compensating/stuck" in observability tooling during the retry window.

**3c. Non-reversible steps**: some steps can't be undone (e.g., an order
already shipped). Design mitigation: order Saga steps from **most
reversible → least reversible** — `availability-check → reserve →
payment → confirm/ship` already follows this (reserving/charging are
reversible; shipping is not). Placing irreversible steps **last** means
by the time you reach them, every earlier reversible step has already
succeeded, minimizing the chance of ever needing to compensate an
irreversible action. If an irreversible step must still be effectively
"undone" after the fact (banking example: money already left the bank's
internal account to the order system), it may simply be recorded as a
loss/write-off rather than reversed.

**3d. Stuck/timeout Sagas**: detected via the same reconciliation
(data-lake-style) pattern as the dormancy example — a centralized view
flags orders/Sagas stuck "in progress" too long, triggering a cleanup
workflow (idempotent, of course) to unwind whatever can still be undone
(e.g., release inventory) even if some earlier effects (e.g., payment
already deducted) require separate remediation.

**Rating**: 4/5 (strong transfer of FinSync's single-writer and
idempotent-consumer patterns into the Saga context; most of the content
was already tacit production knowledge — the value here was mapping it
onto the formal vocabulary (Saga, choreography/orchestration,
compensating transaction, semantic lock) that interviewers expect)
**Date**: 2026-11-09

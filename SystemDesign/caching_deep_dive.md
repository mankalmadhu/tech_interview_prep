# Caching Deep Dive — Interview Prep

Curated Q&A for defending caching design decisions under interview-level
scrutiny: consistency strategies (invalidate / update-in-place / TTL
expiry), the dual-write problem, and eviction policies (LRU vs LFU),
grounded in a FinSync-style account-balance caching use case.

---

## Q&A Log

### Q1: What does caching fundamentally trade off?

**A**: Data liveness (freshness) vs. response latency. Example: caching an
account balance as of a certain timestamp avoids hitting the DB on every
read, at the cost of potentially serving a slightly stale balance.

---

### Q2: On a balance-changing transaction, how do you keep the cache from
serving a stale value?

**A**: Three complementary strategies, chosen per account profile:
- **Invalidate on write** (e.g., in the balance-update consumer) for
  high-value/low-volume accounts (customer accounts) where staleness risk
  must be minimized.
- **Let it expire via TTL** for higher-volume (e.g., corporate) accounts
  where a bounded staleness window is acceptable, as long as the TTL
  isn't too long.
- **Update in place** (write-through) is also possible but reserved for
  simpler cases.

---

### Q3: Why not always prefer write-through (update cache directly) over
invalidation, even when it saves a DB round-trip on the next read?

**A**: Write-through becomes risky under **multiple concurrent writers** to
the same key — races between writers can leave the cache holding a value
that doesn't match the latest committed DB state. FinSync's per-account
single-writer property (Kafka partitioned by account ID, serializing
writes per account) removes that specific race, which is why write-through
*could* be viable there specifically - but see Q4 for a remaining risk even
under single-writer semantics.

---

### Q4: Even with single-writer-per-account serialization, what can still
go wrong if a consumer writes to the DB and then separately writes to the
cache?

**A**: The classic **dual-write problem** - writing to two independent
systems (DB, cache) with no atomic/transactional guarantee across both. If
the consumer crashes between the two writes, the DB and cache diverge
(e.g., DB commits but the cache write never happens, or vice versa).

**Why invalidation sidesteps this better than write-through**: invalidation
only needs to remove a key; the next read naturally falls through to the
DB (the single source of truth) and repopulates the cache from there. If
even the invalidation write itself fails, the cache is left stale - but TTL
(Q5) bounds how long that staleness can persist, which is a cleaner
safety net than trying to keep two independently-written systems in
lockstep.

---

### Q5: What's the one guardrail that bounds staleness risk regardless of
which consistency strategy is used?

**A**: A reasonable **TTL (expiry)** on every cache entry - it guarantees
an upper bound on staleness even if an invalidation or write-through
update is missed entirely, and recycles long-unused entries.

---

### Q6: When the cache is full, what eviction policy do you reach for
first, and what's its weakness?

**A**: **LRU (Least Recently Used)** is the obvious first choice. Weakness:
under high-volume/bursty traffic, the recency window can be so short that
genuinely "hot" items get evicted by a burst of unrelated one-off
accesses (thrashing).

**LFU (Least Frequently Used)** addresses this by tracking access
*frequency* instead of/alongside recency - at the cost of needing an
additional counter per entry.

---

### Q7: What's LFU's own weakness, and how is it mitigated?

**A**: An item accessed heavily in the past (e.g., 1000 times last week)
but untouched since can accumulate a permanently high frequency count and
never get evicted, effectively squatting in the cache forever ("cache
pollution" from stale favorites).

**Mitigations**:
1. **TTL on cache entries** - bounds how long any single entry, regardless
   of frequency, can occupy the cache.
2. **Tiered LFU + LRU** - use frequency as the primary eviction signal, but
   break ties *within the same frequency bucket* using recency (LRU). This
   is exactly how LeetCode's LFU Cache (LC 460) problem is structured,
   and the implementation approach mirrors this directly - see
   `PracticeDSA/cache/lru_cache.py` for the LRU building block this is
   built on top of.

---

### Q8: LRU Cache implementation - what data structure(s) give O(1)
get/put, and why?

**A**: **Hash map + doubly linked list (DLL)**:
- The dict maps `key -> node` directly (not just the value), so a node
  can be located in O(1) and then unlinked/relinked in O(1) via its own
  `prev`/`next` pointers (no search needed to find neighbors).
- The DLL tracks access-order recency only - `prev`/`next` encode
  "accessed more/less recently than," with no relationship to what the
  cached keys/values actually represent.
- Each node stores its own `key` (not just the value) so that on
  eviction, the matching dict entry can also be removed in O(1) - without
  the key, you'd have the node's value but no way to know which dict
  entry to pop.
- Sentinel head/tail nodes avoid `None`-checks at the boundaries.

See `PracticeDSA/cache/lru_cache.py` for the full implementation
(catalog #100, rated 4/5) - built around two composable primitives,
`_remove(node)` and `_add_to_front(node)`, reused across `get`, `put`'s
update-in-place path, and capacity eviction, instead of duplicating
pointer-manipulation logic in three places.

**Complexity**: O(1) time for both get and put; O(N) space (one dict
entry + one DLL node per cached key), N = capacity.

**Practical note**: this is what Python's `OrderedDict` already implements
internally (`move_to_end` + `popitem(last=False)` give the same O(1) LRU
semantics) - in production, `OrderedDict` would be the pragmatic choice;
the hand-rolled version is for interview/from-scratch purposes.

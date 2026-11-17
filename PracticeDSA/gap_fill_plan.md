# DSA Gap-Fill Plan

Source: an `explore` subagent audit of all 81 original reviewed problems
(2026-10-07), which produced a `GAPS` list of staff/principal-level
topics/patterns NOT represented (or only minimally represented) in the
repo at that time. This file tracks that original list end-to-end so
nothing gets silently dropped. Nothing here is being discarded — low
priority items are marked explicitly rather than deleted.

Each item, once started, gets its own scratch file in
`PracticeDSA/review/`, is debugged Socratically, stress-tested, ported
to a permanent file, and added to `PracticeDSA/problem_catalog.json`
per `.agents/rules/interview_tutor.md`.

## Status legend
- ✅ Done
- 🔜 Queued next
- ⏳ Identified, not yet started
- ⬇️ Lower priority (rare in interviews at this level) — kept on the
  list, not discarded, just deprioritized

## Original GAPS list (verbatim source, 2026-10-07) + current status

| # | Gap item (from original audit) | Status | Notes |
|---|---|---|---|
| 1 | Trie | ✅ | `PracticeDSA/trie/trie.py` |
| 2 | Union-Find / Disjoint Set | ✅ | Redundant Connection, Accounts Merge, weighted Union-Find |
| 3 | Minimum Spanning Tree (Kruskal / Prim) | ✅ | Min Cost to Connect All Points |
| 4 | Heap-based k-way merge and median-of-stream | ✅ | k-way merge (Merge K Sorted Lists); median-of-stream (`PracticeDSA/heaps/find_median_data_stream.py`) |
| 5 | LRU/LFU cache and other design problems | ✅ | `PracticeDSA/cache/lru_cache.py`, `lfu_cache.py` |
| 6 | Segment tree, Fenwick tree, sparse table, range-query | ⏳ | Segment + Fenwick done; **sparse table not done** ⬇️ |
| 7 | SCC, bridges, articulation points, advanced graph algos | ✅ | Critical Connections in a Network (`critical_connections.py`, catalog #110, Tarjan's bridges) done; **SCC, articulation points** ⬇️ (same disc/low family, lower marginal signal after bridges) |
| 8 | Network flow, bipartite matching, weighted DAG shortest paths | ✅ | Bipartite Matching (`bipartite_matching.py`, catalog #114, Kuhn's algorithm) done; **network flow, weighted DAG shortest paths** ⬇️ (lower marginal signal given matching is the headline pattern here) |
| 9 | Bellman-Ford and Floyd-Warshall | ✅ | done |
| 10 | Advanced string algos: KMP, Z-algorithm, Rabin-Karp, suffix arrays, rolling hash | ⏳ | KMP + Rabin-Karp done; **Z-algorithm, suffix arrays not done** ⬇️ |
| 11 | Interval DP, bitmask DP, digit DP, tree DP, DP optimizations | ✅ | Burst Balloons (`burst_balloons.py`, catalog #102), Partition to K Equal Sum Subsets (`partition_k_equal_sum_subsets.py`, catalog #103), House Robber III (`house_robber_iii.py`, catalog #106) done; Digit DP (`digit_dp.py`, catalog #117, tight/limit mechanism) done; **DP optimizations** ⬇️ |
| 12 | 2D/grid DP (minimally represented) | ✅ | Minimum Path Sum (`minimum_path_sum.py`, catalog #107) done |
| 13 | Advanced monotonic deque / sliding-window maximum | ✅ | Sliding Window Maximum, in `stacks/` |
| 14 | Prefix-tree autocomplete / word dictionaries | ✅ | Trie, Word Search II, Longest Word in Dictionary |
| 15 | Reservoir sampling, randomized quickselect, probabilistic DS | 🔄 | quickselect ✅ (`PracticeDSA/search_n_sort/kth_smallest_elem.py`); **reservoir sampling / probabilistic DS still open** ⬇️ (niche, low interview signal outside data-heavy roles) |
| 16 | Circular linked lists, doubly linked lists, skip lists, linked-list intersection/reordering | ✅ | Copy List with Random Pointer (`copy_list_with_random_pointer.py`, catalog #104), Reorder List (`reorder_list.py`, catalog #105), Intersection of Two Linked Lists (`intersection_of_two_linked_lists.py`, catalog #109) done; **circular LL, skip list** ⬇️ (niche beyond what's covered) |
| 17 | Concurrency, threading, rate limiting, system-design-oriented coding problems | ✅ | Print In Order (catalog #115), Bounded-Buffer Producer-Consumer (catalog #116) done; rate limiter already covered in System Design track |

## Currently queued (next up, in order)

User opted to cover the previously-deprioritized items after all.
Progress:
1. ✅ Reservoir Sampling — done (Linked List Random Node, LC 382), catalog #111
2. ✅ Z-Algorithm — done ([L,R] window technique + z_search), catalog #112
3. ✅ Sparse Table — done (RMQ via power-of-2 overlapping ranges), catalog #113
4. ✅ Digit DP — done (tight/limit MSB-first digit construction, memoize on
   (pos, remaining_sum) only when not tight), catalog #117
5. ✅ Bipartite Matching — done (Kuhn's algorithm, DFS augmenting path; recursion-error
   debug on scoping the `visited` guard correctly), catalog #114
6. ✅ Concurrency-coding — Print In Order (catalog #115) + Bounded-Buffer
   Producer-Consumer (catalog #116) done

## Extended gap-fill queue: CLOSED

All items in the extended queue (Reservoir Sampling, Z-Algorithm, Sparse
Table, Digit DP, Bipartite Matching, Concurrency-coding) are now done.

## After the queue: remaining open items to revisit (not discarded)

- SCC / articulation points beyond bridges — low marginal signal after
  Critical Connections (same disc/low family), still deprioritized ⬇️

## Gap-fill cycle: original punch list COMPLETE; extended cycle in progress

All originally agreed punch-list items are done: Tree DP (House Robber III),
2D/grid DP (Minimum Path Sum, Dungeon Game), SCC/bridges (Critical
Connections), linked-list intersection. Remaining items above are explicitly
deprioritized. Extended cycle (reservoir sampling, Z-algorithm, sparse
table, digit DP, bipartite matching, concurrency-coding) is now in
progress per user request to not skip these after all.

## Note on the "32" estimate

The original gap-fill plan quoted "~30-40 essential problems" / "32"
as a rough day-count estimate, not a fixed enumerated list. The table
above is the actual source of truth going forward — the final count
will be whatever it naturally lands on once every row is resolved or
deliberately deprioritized.

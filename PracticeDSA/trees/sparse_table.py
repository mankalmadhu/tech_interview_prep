"""
Sparse Table (Range Minimum Query, static array)

Given a static array A (no updates), answer many RMQ(l, r) queries
(min of A[l..r], inclusive) in O(1) per query after O(N log N)
preprocessing. Classic alternative to Segment Tree / Fenwick Tree
(see range_min_query_mutable.py, range_sum_query_mutable.py in this
folder) when the array never changes.

Core idea: precompute the min over every range whose length is a
power of 2, for every valid starting index.
  table[k][i] = min(A[i .. i + 2^k - 1])

Build (bottom-up over "levels" k): split a length-2^k range into
two length-2^(k-1) halves and combine their precomputed mins:
  table[k][i] = min(table[k-1][i], table[k-1][i + 2^(k-1)])
  table[0][i] = A[i]  (length-1 ranges, trivially just the element)

Query: for an arbitrary [l, r] of length `length = r-l+1` (not
necessarily a power of 2), let k = floor(log2(length)). Two
overlapping length-2^k ranges cover [l, r]:
  - one anchored at the start: [l, l + 2^k - 1]
  - one anchored at the end:   [r - 2^k + 1, r]
Their union is exactly [l, r] (since 2^k > length/2, they must
overlap). The overlap is harmless because min is idempotent --
re-including an already-seen element doesn't change the result
(this property does NOT hold for sum, so sparse tables work for
min/max/gcd/and/or but not sum).
  answer = min(table[k][l], table[k][r - 2**k + 1])

Complexity: O(N log N) time and space to build, O(1) time per query
(vs. Segment Tree's O(log N) build-per-update / O(log N) per query,
which sparse table trades away since it can't support updates).
"""

import math


class SparseTable:
    def __init__(self, arr):
        self.table = self.__build_table__(arr)

    def __build_table__(self, arr):
        n = len(arr)
        max_k = int(math.log2(n)) + 1

        st = [[0] * n for _ in range(max_k)]
        for i in range(n):
            st[0][i] = arr[i]

        for k in range(1, max_k):
            step = 2 ** (k - 1)
            for i in range(0, n - (2 ** k - 1)):
                st[k][i] = min(st[k - 1][i], st[k - 1][i + step])

        return st

    def query(self, l, r):
        length = r - l + 1
        k = int(math.log2(length))
        return min(self.table[k][l], self.table[k][r - 2 ** k + 1])

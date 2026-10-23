# Range Minimum Query - Mutable (classic Segment Tree problem)
# No single official LeetCode number matches this exactly (LC 307 is
# sum-specific - this is the min/max variant, a very common
# interview question in its own right, and the textbook motivating
# example for Segment Tree since min/max has no invertible-sum trick
# the way Fenwick Tree relies on).
"""
Range Minimum Query - Mutable

Given an integer array nums, implement a class that supports:
- update(index, val): updates nums[index] to val.
- queryMin(left, right): returns the minimum of nums[left..right]
  inclusive (0-indexed, as given to the caller).

Approach: Segment Tree - two equivalent implementations below.

Every node stores the min of its entire range; a leaf stores a
single array element. Internal nodes are computed bottom-up once at
build time (not recomputed per query) - that's the whole point of
paying the build cost upfront so every later query is cheap.

1) SegmentTree (iterative, 2N array, "binary heap" index layout):
   - Array size 2N; leaves live at indices [N, 2N-1] (leaf N+i holds
     nums[i]); internal nodes at indices [1, N-1]; node i's children
     are 2i and 2i+1.
   - Build: seed the leaves, then sweep i = N-1 down to 1 setting
     tree[i] = min(tree[2i], tree[2i+1]) - children always have
     higher indices than their parent in this layout, so by the time
     tree[i] is computed both its children are already filled in.
   - update(index, val): set the leaf, then walk upward
     (i //= 2 each step) recomputing every ancestor as
     min(tree[2i], tree[2i+1]).
   - queryMin(left, right): NOT a top-down descent. Start at the two
     leaves l = N+left, r = N+right and walk upward together. The
     invariant maintained throughout: everything strictly left of
     `l` (at the current level) and strictly right of `r` is already
     outside the query range. So:
       - if l is a right child (odd), its left sibling (l-1) is
         outside the range by that invariant, so l's value can't be
         folded into its parent for a later level - grab tree[l]
         into the running min now, then shift l to l+1 before going
         up, so the next level's parent doesn't wrongly re-include
         l's sibling.
       - symmetric but mirrored for r: if r is a left child (even),
         grab tree[r] now, then shift r to r-1.
       - either way, move both up a level (l //= 2, r //= 2) and
         repeat until l > r.

2) SegmentTreeRecursive (recursive, 4N array, top-down descent):
   - Array size 4N (safe upper bound regardless of whether N is a
     power of 2 - this version isn't a perfectly packed complete
     tree the way the iterative one is).
   - Build: __build__(node, low, high) recursively splits [low,high]
     in half until a single-element leaf, then computes each
     internal node's value as min(left_child, right_child) as the
     recursion unwinds (computation is bottom-up even though the
     calls are made top-down).
   - queryMin: classic three-case recursive descent from the root,
     comparing the current node's [low,high] against the fixed query
     range [left,right]:
       - no overlap (high < left or low > right) -> return +inf,
         stop.
       - full overlap (left <= low and high <= right) -> return this
         node's precomputed value directly, no further recursion.
       - partial overlap -> split at mid, recurse into both
         children (2*node, 2*node+1), combine with min.
   - update(index, val): descend into only the single child whose
     range contains index (unlike build, which always recurses into
     both children) - at the leaf, set the value; as the recursion
     unwinds back up that one path, recompute each ancestor as
     min(children).

Complexity Analysis:
--------------------
Time:  Build - O(N) for both versions.
       queryMin - O(log N) for both (iterative: two leaves walking
       up O(log N) levels; recursive: O(log N) depth, and at most a
       constant number of nodes per level are visited for a given
       query range).
       update - O(log N) for both (one root-to-leaf path).
Space: O(N) for the tree array (2N iterative, 4N recursive - both
       are O(N) asymptotically). Recursive version also uses O(log N)
       call-stack space; iterative version uses none.
"""


class SegmentTree:
    def __init__(self, nums):
        self.N = len(nums)
        self.seg_arr = [0] * (2 * self.N)

        for i in range(self.N):
            self.seg_arr[self.N + i] = nums[i]

        for i in range(self.N - 1, 0, -1):
            self.seg_arr[i] = min(self.seg_arr[2 * i], self.seg_arr[2 * i + 1])

    def __is_even__(self, index):
        return index % 2 == 0

    def update(self, index, val):
        i = self.N + index
        self.seg_arr[i] = val

        while i > 0:
            i = i // 2
            self.seg_arr[i] = min(self.seg_arr[2 * i], self.seg_arr[2 * i + 1])

    def queryMin(self, left, right):
        cur_min = float("inf")
        l = self.N + left
        r = self.N + right
        while l <= r:
            if not self.__is_even__(l):
                cur_min = min(self.seg_arr[l], cur_min)
                l += 1
            if self.__is_even__(r):
                cur_min = min(self.seg_arr[r], cur_min)
                r -= 1
            r //= 2
            l //= 2

        return cur_min


class SegmentTreeRecursive:
    """Same problem, recursive three-case descent instead of the
    iterative upward-walk version above."""

    def __init__(self, nums):
        self.N = len(nums)
        self.seg_arr = [0] * (4 * self.N)
        self.__build__(1, 0, self.N - 1, nums)

    def __build__(self, node, low, high, nums):
        if low == high:
            self.seg_arr[node] = nums[low]
            return

        mid = (low + high) // 2
        self.__build__(2 * node, low, mid, nums)
        self.__build__(2 * node + 1, mid + 1, high, nums)
        self.seg_arr[node] = min(self.seg_arr[2 * node], self.seg_arr[2 * node + 1])

    def update(self, index, val):
        return self.__update__(1, 0, self.N - 1, index, val)

    def __update__(self, node, low, high, index, val):
        if low == high:
            self.seg_arr[node] = val
            return

        mid = (low + high) // 2
        if index <= mid:
            self.__update__(node * 2, low, mid, index, val)
        else:
            self.__update__(node * 2 + 1, mid + 1, high, index, val)

        self.seg_arr[node] = min(self.seg_arr[2 * node], self.seg_arr[2 * node + 1])

    def queryMin(self, left, right):
        return self.__query__(1, 0, self.N - 1, left, right)

    def __query__(self, node, low, high, left, right):
        if left <= low and right >= high:
            return self.seg_arr[node]

        if high < left or low > right:
            return float("inf")

        mid = (low + high) // 2
        return min(
            self.__query__(2 * node, low, mid, left, right),
            self.__query__((2 * node + 1), mid + 1, high, left, right),
        )


if __name__ == "__main__":
    for SegTreeImpl in (SegmentTree, SegmentTreeRecursive):
        st = SegTreeImpl([5, 2, 6, 3, 1, 8])
        assert st.queryMin(0, 5) == 1
        assert st.queryMin(0, 2) == 2
        assert st.queryMin(3, 5) == 1

        st.update(4, 10)
        assert st.queryMin(3, 5) == 3
        assert st.queryMin(0, 5) == 2

    print("Example tests passed!")

    # ---- stress test vs independent brute force ----
    import random

    class BruteForceSegmentTree:
        """Independent reference: plain Python list, O(N) queryMin,
        no segment tree logic shared with the real solution."""

        def __init__(self, nums):
            self.nums = list(nums)

        def update(self, index, val):
            self.nums[index] = val

        def queryMin(self, left, right):
            return min(self.nums[left : right + 1])

    random.seed(42)
    trials = 300
    for t in range(trials):
        n = random.randint(1, 20)
        nums = [random.randint(-50, 50) for _ in range(n)]

        st_iter = SegmentTree(nums)
        st_rec = SegmentTreeRecursive(nums)
        brute = BruteForceSegmentTree(nums)

        num_ops = random.randint(1, 30)
        for _ in range(num_ops):
            op = random.choice(["update", "queryMin"])
            if op == "update":
                idx = random.randint(0, n - 1)
                val = random.randint(-50, 50)
                st_iter.update(idx, val)
                st_rec.update(idx, val)
                brute.update(idx, val)
            else:
                left = random.randint(0, n - 1)
                right = random.randint(left, n - 1)
                expected = brute.queryMin(left, right)
                actual_iter = st_iter.queryMin(left, right)
                actual_rec = st_rec.queryMin(left, right)
                assert expected == actual_iter, (
                    f"iterative mismatch on trial {t}: nums(initial)={nums}\n"
                    f"expected={expected}, actual={actual_iter}, "
                    f"left={left}, right={right}"
                )
                assert expected == actual_rec, (
                    f"recursive mismatch on trial {t}: nums(initial)={nums}\n"
                    f"expected={expected}, actual={actual_rec}, "
                    f"left={left}, right={right}"
                )

    print(f"Stress test passed: {trials} trials.")

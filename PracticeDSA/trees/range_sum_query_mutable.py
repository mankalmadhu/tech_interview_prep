# https://leetcode.com/problems/range-sum-query-mutable/
"""
Range Sum Query - Mutable

Given an integer array nums, implement a class that supports:
- update(index, val): updates nums[index] to val.
- sumRange(left, right): returns the sum of nums[left..right]
  inclusive (0-indexed, as given to the caller).

Approach: Fenwick Tree (Binary Indexed Tree).
- Internally, the Fenwick tree is 1-indexed (index 0 is unused/a
  sentinel) - so a caller's 0-indexed position `i` corresponds to
  Fenwick tree position `i + 1`.
- tree[i] stores the sum of a block of size lowbit(i) ending at
  index i, where lowbit(i) = i & (-i) (the value of i's lowest set
  bit).
- Querying a prefix sum walks DOWNWARD through the tree (shrinking
  i via i -= lowbit(i)), while updating a value walks UPWARD through
  the tree (growing i via i += lowbit(i)) to touch every node whose
  block includes that index.
- sumRange(left, right) = prefix_sum(right+1) - prefix_sum(left)
  (both 1-indexed positions).
- update(index, val): the tree only stores aggregated sums, not raw
  per-index values, so the old value is recovered via
  sumRange(index, index) to compute delta = old_value - val, which
  is then propagated (subtracted) up the tree from that index.
- Construction: an O(N log N) approach directly sums each block via
  slicing. An O(N) approach instead seeds tree[i] = nums[i-1] for
  every 1-indexed position, then does a single pass pushing each
  node's accumulated value up to its immediate parent
  (parent = i + lowbit(i)) - each index does exactly one O(1)
  addition, so the whole pass is O(N).

Complexity Analysis:
--------------------
Time:  Build - O(N) (single accumulation pass, see above).
       sumRange - O(log N) (two downward walks, each O(log N)).
       update - O(log N) (one sumRange lookup + one upward walk,
       both O(log N)).
Space: O(N) for the tree array.
"""


class NumArray:
    def __init__(self, nums):
        self.tree = [0] + [nums[i - 1] for i in range(1, len(nums) + 1)]
        self.__build_tree__(nums)

    def __lowbit__(self, num):
        return num & (-num)

    def __build_tree__(self, nums):
        n = len(nums)
        for i in range(1, n):
            parent = i + self.__lowbit__(i)
            if parent <= n:
                self.tree[parent] += self.tree[i]

    def __prefix_sum__(self, index):
        i = index
        p_sum = 0
        while i > 0:
            p_sum += self.tree[i]
            i -= self.__lowbit__(i)
        return p_sum

    def update(self, index, val):
        diff = self.sumRange(index, index) - val
        i = index + 1
        while i < len(self.tree):
            self.tree[i] = self.tree[i] - diff
            i += self.__lowbit__(i)

    def sumRange(self, left, right):
        return self.__prefix_sum__(right + 1) - self.__prefix_sum__(left)


class FenwickTreeBasic:
    """
    Simpler/naive Fenwick Tree - the common "online example" style:
    constructor takes the array directly, starts as an all-zero tree
    of the same size, then builds by calling `update` once per input
    element (i.e. update(i, delta) ADDS delta, it doesn't set an
    absolute value like NumArray.update above does).

    Kept alongside NumArray purely for recall of this common/basic
    form (plain size-only constructor, build by calling `update`
    once per element externally) - functionally equivalent to
    NumArray, just O(N log N) to build (N calls to the O(log N)
    update) instead of NumArray's O(N) single-pass build.

    query(i) returns the prefix sum [0..i] (inclusive, 0-indexed
    input); range_query(left, right) is sum[left..right].
    """

    def __init__(self, n: int):
        self.n = n
        self.bit = [0] * (n + 1)

    def update(self, i: int, delta: int) -> None:
        i += 1
        while i <= self.n:
            self.bit[i] += delta
            i += i & (-i)

    def query(self, i: int) -> int:
        i += 1
        total = 0
        while i > 0:
            total += self.bit[i]
            i -= i & (-i)
        return total

    def range_query(self, left: int, right: int) -> int:
        return self.query(right) - (self.query(left - 1) if left > 0 else 0)


if __name__ == "__main__":
    na = NumArray([1, 3, 5])
    assert na.sumRange(0, 2) == 9
    na.update(1, 2)
    assert na.sumRange(0, 2) == 8

    print("Example tests passed!")

    # ---- stress test vs independent brute force ----
    import random

    class BruteForceNumArray:
        """Independent reference: plain Python list, O(N) sumRange,
        no Fenwick tree logic shared with the real solution."""

        def __init__(self, nums):
            self.nums = list(nums)

        def update(self, index, val):
            self.nums[index] = val

        def sumRange(self, left, right):
            return sum(self.nums[left : right + 1])

    random.seed(42)
    trials = 300
    for t in range(trials):
        n = random.randint(1, 20)
        nums = [random.randint(-50, 50) for _ in range(n)]

        na = NumArray(nums)
        brute = BruteForceNumArray(nums)

        num_ops = random.randint(1, 30)
        for _ in range(num_ops):
            op = random.choice(["update", "sumRange"])
            if op == "update":
                idx = random.randint(0, n - 1)
                val = random.randint(-50, 50)
                na.update(idx, val)
                brute.update(idx, val)
            else:
                left = random.randint(0, n - 1)
                right = random.randint(left, n - 1)
                expected = brute.sumRange(left, right)
                actual = na.sumRange(left, right)
                assert expected == actual, (
                    f"mismatch on trial {t}: nums(initial)={nums}\n"
                    f"expected={expected}, actual={actual}, "
                    f"left={left}, right={right}"
                )

    print(f"Stress test passed: {trials} trials.")

    # ---- FenwickTreeBasic: basic size-input constructor ----
    ft = FenwickTreeBasic(3)
    for idx, v in enumerate([1, 3, 5]):
        ft.update(idx, v)
    assert ft.range_query(0, 2) == 9
    ft.update(1, -1)  # add -1 to index 1 (val was 3 -> now 2)
    assert ft.range_query(0, 2) == 8

    random.seed(11)
    trials = 300
    for t in range(trials):
        n = random.randint(1, 20)
        nums = [random.randint(-50, 50) for _ in range(n)]
        ftn = FenwickTreeBasic(n)
        for idx, v in enumerate(nums):
            ftn.update(idx, v)
        brute = BruteForceNumArray(nums)

        num_ops = random.randint(1, 30)
        for _ in range(num_ops):
            op = random.choice(["update", "range"])
            if op == "update":
                idx = random.randint(0, n - 1)
                delta = random.randint(-50, 50)
                ftn.update(idx, delta)
                brute.update(idx, brute.nums[idx] + delta)
            else:
                left = random.randint(0, n - 1)
                right = random.randint(left, n - 1)
                expected = brute.sumRange(left, right)
                actual = ftn.range_query(left, right)
                assert expected == actual, (
                    f"FenwickTreeBasic mismatch on trial {t}: nums(initial)={nums}\n"
                    f"expected={expected}, actual={actual}, "
                    f"left={left}, right={right}"
                )

    print(f"FenwickTreeBasic stress test passed: {trials} trials.")

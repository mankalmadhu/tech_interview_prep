# https://leetcode.com/problems/partition-to-k-equal-sum-subsets/
"""
Partition to K Equal Sum Subsets

Given an integer array nums and an integer k, return true if it is
possible to divide this array into k non-empty subsets whose sums are
all equal.

Example:
Input: nums = [4,3,2,3,5,2,1], k = 4
Output: true
Explanation: It's possible to divide it into 4 subsets (5), (1,4),
(2,3), (2,3) with equal sums.

Constraints (relevant for approach): 1 <= k <= len(nums) <= 16

Approach: Bitmask DP over "which indices have been used so far".
- Upfront pruning (all must hold, else immediately impossible):
    * len(nums) >= k (need at least one element per subset)
    * sum(nums) % k == 0 -> target = sum(nums) // k
    * max(nums) <= target (a single oversized element dooms every
      partition, since every element must land in *some* subset -
      nothing can be discarded)
- Since n <= 16, a mask (an n-bit integer where bit i means "index i
  has been used") can represent every subset of indices, giving only
  2^n <= 65536 reachable states - small enough to memoize directly.
- Key simplifying insight: buckets are interchangeable, so instead of
  tracking k separate running sums, mask_sum(mask) % target gives the
  running sum of the *one* currently in-progress bucket. Every
  previously-closed bucket contributes an exact multiple of target,
  which vanishes under % target.
- dp[mask] = True means "mask is a reachable state" (i.e. there is
  some valid way to have packed exactly these indices into complete +
  one in-progress bucket). To check mask, try every set bit i as a
  hypothesis for "the index added last":
      dp[mask] = True if, for some set bit i in mask,
          dp[mask without i] is True AND
          (mask_sum(mask without i) % target) + nums[i] <= target
  Base case: dp[0] = True (no elements placed yet, trivially valid).
  These per-bit hypotheses are mutually exclusive alternative
  histories being OR'd together - not simultaneous overlapping
  groupings. Only one (if any) needs to check out for dp[mask] to be
  True; which one is irrelevant since we only need a yes/no answer.
- Answer: dp[full_mask] where full_mask = (1 << n) - 1.
- Optional optimization (not implemented here): mask_sum(mask) can be
  computed in O(1) via mask_sum(mask) = mask_sum(mask without one set
  bit i) + nums[i], precomputed once for all 2^n masks in O(2^n)
  total. That drops overall time from O(n^2 * 2^n) to O(n * 2^n).

Complexity Analysis:
---------------------
Time:  O(N^2 * 2^N) - 2^N distinct masks, each doing O(N) work in the
       loop over set bits, and each of those recomputing mask_sum in
       O(N).
Space: O(2^N) for the memo table (one entry per reachable mask).
"""


class Solution:
    def canPartitionKSubsets(self, nums, k):
        if len(nums) < k:
            return False

        total = sum(nums)
        target = total // k
        if total % k != 0 or max(nums) > target:
            return False

        dp = {0: True}
        full_mask = (1 << len(nums)) - 1
        return self._sum_rec(nums, full_mask, dp, target)

    def _sum_rec(self, nums, mask, dp, target):
        if mask in dp:
            return True

        for i in range(len(nums)):
            if not (mask & (1 << i)):
                continue

            cur_mask = mask ^ (1 << i)
            reachable = self._sum_rec(nums, cur_mask, dp, target)
            cur_sum = self._mask_sum(cur_mask, nums)

            if reachable and (cur_sum % target) + nums[i] <= target:
                dp[mask] = True

        return mask in dp

    def _mask_sum(self, mask, nums):
        total = 0
        for i in range(len(nums)):
            if mask & (1 << i):
                total += nums[i]
        return total


if __name__ == "__main__":
    sol = Solution()
    assert sol.canPartitionKSubsets([4, 3, 2, 3, 5, 2, 1], 4) is True
    assert sol.canPartitionKSubsets([1, 2, 3, 4], 3) is False
    assert sol.canPartitionKSubsets([2, 2, 2, 2], 2) is True

    print("Example tests passed!")

    # ---- stress test vs brute-force bucket-assignment oracle ----
    import random

    def brute_force_can_partition(nums, k):
        if len(nums) < k:
            return False
        total = sum(nums)
        if total % k != 0:
            return False
        target = total // k
        if max(nums) > target:
            return False

        buckets = [0] * k
        nums_sorted = sorted(nums, reverse=True)

        def backtrack(idx):
            if idx == len(nums_sorted):
                return True
            for b in range(k):
                if buckets[b] + nums_sorted[idx] <= target:
                    buckets[b] += nums_sorted[idx]
                    if backtrack(idx + 1):
                        return True
                    buckets[b] -= nums_sorted[idx]
                if buckets[b] == 0:
                    # Avoid redundant empty-bucket branches.
                    break
            return False

        return backtrack(0)

    random.seed(42)
    trials = 200
    for t in range(trials):
        n = random.randint(1, 9)
        nums = [random.randint(1, 6) for _ in range(n)]
        k = random.randint(1, n)

        expected = brute_force_can_partition(list(nums), k)
        actual = sol.canPartitionKSubsets(list(nums), k)
        assert expected == actual, (
            f"trial {t}: nums={nums} k={k} expected={expected} actual={actual}"
        )

    print(f"Stress test passed: {trials} trials.")

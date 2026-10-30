# https://leetcode.com/problems/burst-balloons/
"""
Burst Balloons

You are given n balloons, indexed from 0 to n - 1. Each balloon is
painted with a number on it represented by an array nums. You are
asked to burst all the balloons.

If you burst the ith balloon, you will get nums[i - 1] * nums[i] *
nums[i + 1] coins. If i - 1 or i + 1 goes out of bounds of the array,
then treat it as if there is a balloon with a value of 1.

Return the maximum coins you can collect by bursting the balloons
wisely.

Example:
Input: nums = [3,1,5,8]
Output: 167
Explanation:
nums = [3,1,5,8] -- > [3,5,8] --> [3,8] --> [8] --> []
coins =  3*1*5    +    3*5*8   +   1*3*8  +  1*8*1 = 167

Approach: Interval DP, framed around "which balloon is burst LAST".
- Greedy (always burst the locally-best balloon) fails: bursting a
  balloon permanently destroys its original neighbors, so a good
  local choice can block a much better global combination later.
  Since the full search space of burst orders is O(n!), we need
  overlapping subproblems instead.
- Key reframing: rather than asking "which balloon do I burst
  first" in a range, ask "which balloon do I burst LAST". If
  balloon k is the last one burst within the half-open range
  (left, right), then at that moment every other balloon strictly
  between left and right is already gone - so k's neighbors are
  guaranteed to be exactly nums[left] and nums[right] themselves,
  regardless of what order the rest of the range was burst in. This
  is what makes the range cleanly splittable into two independent
  subproblems: (left, k) and (k, right).
- dp(left, right) = best coins from optimally bursting every balloon
  strictly between left and right (left/right themselves are never
  burst inside this call - they are the fixed boundary values used
  in the product). For a fixed candidate k:
      total(k) = nums[left] * nums[k] * nums[right]
                 + dp(left, k) + dp(k, right)
  dp(left, right) = max(total(k) for k in (left, right)).
  Base case: dp(left, right) = 0 when right == left + 1 (no
  balloons strictly between them).
- Padding: nums is padded with a virtual 1 on each end (nums[0] and
  nums[n+1]), so the very first and last real balloons still have a
  defined neighbor value without any special-casing inside the
  recursion. The outermost call is just dp(0, n+1) - the same
  formula applied once more, treating the two virtual balloons as
  the outermost fixed boundary.
- Implemented top-down (recursion + memoization keyed by
  (left, right)) rather than bottom-up tabulation - same recurrence,
  bottom-up just computes subproblems in increasing range-length
  order instead of via the call stack. No new algorithmic insight,
  so not worth re-deriving separately for interview purposes.

Complexity Analysis:
---------------------
Time:  O(N^3) - O(N^2) distinct (left, right) subproblems, each
       doing O(N) work trying every candidate k.
Space: O(N^2) for the memo table (one entry per (left, right) pair).
"""


class Solution:
    def maxCoins(self, nums):
        nums_padded = [1] + nums + [1]
        dp = {}
        return self._max_coins_rec(nums_padded, dp, 0, len(nums_padded) - 1)

    def _max_coins_rec(self, nums, dp, left, right):
        if right == left + 1:
            return 0

        if (left, right) in dp:
            return dp[(left, right)]

        cur_max = 0
        for k in range(left + 1, right):
            cur_total = (
                nums[left] * nums[k] * nums[right]
                + self._max_coins_rec(nums, dp, left, k)
                + self._max_coins_rec(nums, dp, k, right)
            )
            cur_max = max(cur_total, cur_max)

        dp[(left, right)] = cur_max
        return dp[(left, right)]


if __name__ == "__main__":
    sol = Solution()
    assert sol.maxCoins([3, 1, 5, 8]) == 167
    assert sol.maxCoins([1, 5]) == 10
    assert sol.maxCoins([]) == 0
    assert sol.maxCoins([7]) == 7

    print("Example tests passed!")

    # ---- stress test vs brute-force (try every burst order) ----
    import random
    from itertools import permutations

    def brute_force_max_coins(nums):
        n = len(nums)
        if n == 0:
            return 0

        best = 0
        for order in permutations(range(n)):
            # simulate bursting in this order using (original_index, value)
            # pairs, so we can track a balloon's *current* neighbors as
            # others get removed
            balloons = list(enumerate(nums))
            total = 0
            for target_idx in order:
                pos = next(
                    i for i, (orig_idx, _) in enumerate(balloons)
                    if orig_idx == target_idx
                )
                left_val = balloons[pos - 1][1] if pos - 1 >= 0 else 1
                right_val = (
                    balloons[pos + 1][1] if pos + 1 < len(balloons) else 1
                )
                total += left_val * balloons[pos][1] * right_val
                balloons.pop(pos)
            best = max(best, total)
        return best

    random.seed(42)
    trials = 100
    for t in range(trials):
        size = random.randint(0, 6)
        nums = [random.randint(1, 20) for _ in range(size)]
        expected = brute_force_max_coins(nums)
        actual = sol.maxCoins(nums)
        assert expected == actual, (
            f"trial {t}: nums={nums} expected={expected} actual={actual}"
        )

    print(f"Stress test passed: {trials} trials.")

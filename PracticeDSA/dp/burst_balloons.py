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


class SolutionBottomUp:
    """Same recurrence as Solution, but iterative/tabulated instead of
    top-down with memoization. dp is keyed by (left, right) tuples
    (rather than a 2D array) to make the subproblem identity explicit.

    Fill order is driven by `length` = number of vals[] entries spanned
    by (left, right), i.e. length = right - left + 1. Any subproblem
    dp[(left, right)] only ever depends on dp[(left, k)] and
    dp[(k, right)] for some k strictly between left and right - both of
    those have a strictly smaller (right - left) gap than the current
    pair, since k is strictly inside it. So iterating `length` in
    increasing order guarantees every dependency was already written in
    an earlier pass of the outer loop, never the current or a later one.

    Base case: length == 2 (right == left + 1, no balloon strictly
    between left and right) must be seeded explicitly as 0 - a plain
    dict has no implicit default the way a 2D array initialized to 0
    does, so skipping this seeding step causes a KeyError the first
    time length == 3 tries to look up an adjacent pair.
    """

    def maxCoins(self, nums):
        vals = [1] + nums + [1]
        m = len(vals)
        dp = {}

        for left in range(m - 1):
            dp[(left, left + 1)] = 0

        for length in range(3, m + 1):
            for left in range(0, m - length + 1):
                right = left + length - 1
                best = 0
                for k in range(left + 1, right):
                    coins = vals[left] * vals[k] * vals[right]
                    total = dp[(left, k)] + coins + dp[(k, right)]
                    best = max(best, total)
                dp[(left, right)] = best

        return dp[(0, m - 1)]


class SolutionTwoLoop:
    """Same recurrence and dict-keyed dp as SolutionBottomUp, but
    expressed with plain left/right nested loops instead of an explicit
    `length` loop. Same dependency guarantee, different framing:
      - dp[(left, k)]: same left, smaller right -> already computed
        earlier in THIS left's inner loop (right ascends).
      - dp[(k, right)]: bigger left (k > left), smaller right ->
        already computed in an EARLIER outer iteration (left descends
        from m - 1 down to 0).

    A naive ascending-left/ascending-right version is WRONG: at
    left = 0 it would need dp[(k, right)] for some k > 0, but the outer
    loop hasn't reached left = k yet. Iterating left in descending
    order is what fixes that ordering.
    """

    def maxCoins(self, nums):
        vals = [1] + nums + [1]
        m = len(vals)
        dp = {}

        for left in range(m - 1):
            dp[(left, left + 1)] = 0

        for left in range(m - 1, -1, -1):
            for right in range(left + 2, m):
                best = 0
                for k in range(left + 1, right):
                    coins = vals[left] * vals[k] * vals[right]
                    best = max(best, dp[(left, k)] + coins + dp[(k, right)])
                dp[(left, right)] = best

        return dp[(0, m - 1)]


if __name__ == "__main__":
    sol = Solution()
    assert sol.maxCoins([3, 1, 5, 8]) == 167
    assert sol.maxCoins([1, 5]) == 10
    assert sol.maxCoins([]) == 0
    assert sol.maxCoins([7]) == 7

    sol2 = SolutionBottomUp()
    assert sol2.maxCoins([3, 1, 5, 8]) == 167
    assert sol2.maxCoins([1, 5]) == 10
    assert sol2.maxCoins([]) == 0
    assert sol2.maxCoins([7]) == 7

    sol3 = SolutionTwoLoop()
    assert sol3.maxCoins([3, 1, 5, 8]) == 167
    assert sol3.maxCoins([1, 5]) == 10
    assert sol3.maxCoins([]) == 0
    assert sol3.maxCoins([7]) == 7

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
        actual2 = sol2.maxCoins(nums)
        assert expected == actual2, (
            f"trial {t}: nums={nums} expected={expected} actual2={actual2}"
        )
        actual3 = sol3.maxCoins(nums)
        assert expected == actual3, (
            f"trial {t}: nums={nums} expected={expected} actual3={actual3}"
        )

    print(f"Stress test passed: {trials} trials.")

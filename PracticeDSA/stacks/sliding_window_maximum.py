# https://leetcode.com/problems/sliding-window-maximum/
"""
Sliding Window Maximum

Given an integer array nums and a window size k, return an array of
the max value in each contiguous window of size k as it slides from
left to right across nums (one output value per window position,
output length = len(nums) - k + 1).

Approach: Monotonic Deque.
- Maintain a deque of indices (not values) from the current window,
  kept in strictly decreasing order of their values front-to-back.
- For each new index i:
    - pop from the back while the back's value (nums[q[-1]]) is
      smaller than nums[i] - those values can never be the max of
      any future window once a bigger value has entered from the
      right, so they're discarded for good.
    - push i to the back.
    - once the window has reached size k, pop from the front if the
      front index has fallen outside the window
      (front_index <= i - k), then the front of the deque is this
      window's max.

Complexity Analysis:
--------------------
Time:  O(N) amortized - each index is pushed exactly once and popped
       at most once (from either end) across the entire run, so
       total push/pop operations summed over all N iterations is
       O(N), not O(N) per iteration.
Space: O(K) - the deque holds at most k indices at any time (bounded
       by the window size, often fewer due to monotonic pruning).
"""
from collections import deque


def solve(nums, k):
    l = 0
    q = deque()

    n = len(nums)
    result = []

    for i in range(n):
        while q and nums[q[-1]] < nums[i]:
            q.pop()

        q.append(i)

        if (i - l) == k - 1:
            l += 1

            if q[0] <= (i - k):
                q.popleft()

            result.append(nums[q[0]])

    return result


if __name__ == "__main__":
    assert solve([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
    assert solve([1], 1) == [1]
    assert solve([9, 11], 2) == [11]

    print("Example tests passed!")

    # ---- stress test vs independent brute force ----
    import random

    def brute_force(nums, k):
        return [max(nums[i : i + k]) for i in range(len(nums) - k + 1)]

    random.seed(42)
    trials = 300
    for t in range(trials):
        n = random.randint(1, 30)
        k = random.randint(1, n)
        nums = [random.randint(-50, 50) for _ in range(n)]

        expected = brute_force(nums, k)
        actual = solve(nums, k)
        assert expected == actual, (
            f"mismatch on trial {t}: nums={nums}, k={k}\n"
            f"expected={expected}, actual={actual}"
        )

    print(f"Stress test passed: {trials} trials.")

# https://leetcode.com/problems/minimum-path-sum/
"""
Minimum Path Sum

Given an m x n grid filled with non-negative numbers, find a path
from top-left to bottom-right which minimizes the sum of all numbers
along its path. You can only move either down or right at any point.

Example:
Input: grid = [[1,3,1],[1,5,1],[4,2,1]]
Output: 7
Explanation: Path 1 -> 3 -> 1 -> 1 -> 1 minimizes the sum.

Approach: 2D grid DP, bottom-up, filled in row-major order.
- dp[i][j] = cost of the cheapest path from (0,0) to (i,j).
- Any cell (i,j) can only be reached from above (i-1,j) or from the
  left (i,j-1), so:
      dp[i][j] = grid[i][j] + min(dp[i-1][j], dp[i][j-1])
- To avoid special-casing the first row/column (which only have ONE
  valid predecessor, not two), pad dp to (rows+1) x (cols+1) with
  grid indices shifted by +1, and prime just the two "virtual"
  predecessors of the start cell with 0:
      dp[1][0] = 0   # virtual predecessor above (0,0)
      dp[0][1] = 0   # virtual predecessor left of (0,0)
  Every other out-of-bounds predecessor stays +inf, so min() always
  picks the real neighbor automatically for the rest of row 0 /
  column 0 - no explicit base-case branching needed anywhere in the
  main loop.
- Fill order must be row-major (or any order where a cell's top and
  left neighbors are filled before it) since dp[i][j] depends on
  both. Answer is dp[rows][cols] (the shifted bottom-right corner).

Complexity Analysis:
---------------------
Time:  O(M*N) - every cell computed once, O(1) work per cell.
Space: O(M*N) for the padded dp table (could be optimized to O(N)
       with a single rolling row, since each row only depends on the
       previous row - not implemented here).
"""


class Solution:
    def minPathSum(self, grid):
        if not grid or not grid[0]:
            return 0

        rows, cols = len(grid), len(grid[0])
        dp = [[float("inf")] * (cols + 1) for _ in range(rows + 1)]

        dp[1][0] = 0
        dp[0][1] = 0

        for i in range(rows):
            for j in range(cols):
                dp[i + 1][j + 1] = grid[i][j] + min(dp[i][j + 1], dp[i + 1][j])

        return dp[rows][cols]


if __name__ == "__main__":
    sol = Solution()

    assert sol.minPathSum([[1, 3, 1], [1, 5, 1], [4, 2, 1]]) == 7
    assert sol.minPathSum([[1, 2, 3], [4, 5, 6]]) == 12
    assert sol.minPathSum([[5]]) == 5
    assert sol.minPathSum([[1, 2, 3]]) == 6
    assert sol.minPathSum([[1], [2], [3]]) == 6

    print("Example tests passed!")

    # ---- stress test vs brute-force (try every down/right path) ----
    import random

    def brute_force(grid):
        rows, cols = len(grid), len(grid[0])

        def helper(i, j):
            if i == rows - 1 and j == cols - 1:
                return grid[i][j]
            best = float("inf")
            if i + 1 < rows:
                best = min(best, helper(i + 1, j))
            if j + 1 < cols:
                best = min(best, helper(i, j + 1))
            return grid[i][j] + best

        return helper(0, 0)

    def random_grid(max_dim):
        rows = random.randint(1, max_dim)
        cols = random.randint(1, max_dim)
        return [[random.randint(0, 50) for _ in range(cols)] for _ in range(rows)]

    random.seed(99)
    trials = 300
    for t in range(trials):
        grid = random_grid(6)
        expected = brute_force(grid)
        actual = sol.minPathSum(grid)
        assert expected == actual, f"trial {t}: expected={expected} actual={actual}"

    print(f"Stress test passed: {trials} trials.")

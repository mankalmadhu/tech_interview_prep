# https://leetcode.com/problems/dungeon-game/
"""
Dungeon Game

The demons had captured the princess and imprisoned her in the
bottom-right corner of a dungeon. The dungeon consists of m x n rooms
laid out in a 2D grid. Our valiant knight was initially positioned in
the top-left room and must fight his way through the dungeon to
rescue the princess.

The knight has an initial health point represented by a positive
integer. If at any point his health point drops to 0 or below, he
dies immediately.

Some rooms are guarded by demons (negative integers), so the knight
loses health upon entering these rooms; other rooms are either empty
(0) or contain magic orbs that increase the knight's health
(positive integers). The knight may only move rightward or downward
in each step.

Return the knight's minimum initial health so that he can rescue the
princess.

Example:
Input: dungeon = [[-2,-3,3],[-5,-10,1],[10,30,-5]]
Output: 7
Explanation: Optimal path RIGHT -> RIGHT -> DOWN -> DOWN needs an
initial health of at least 7.

Approach: 2D grid DP, filled BACKWARD from the destination.
- Unlike Minimum Path Sum, greedily maximizing health along the way
  doesn't work here - what matters is the worst dip below the "must
  stay >= 1" floor, not the running total. So dp[i][j] is defined as
  "minimum HP needed entering (i,j) to survive everything from here
  to the destination" - which can only be computed once everything
  downstream of (i,j) is already known, forcing a backward fill.
- Base case (destination): the knight needs entering_health +
  dungeon[m-1][n-1] >= 1, AND entering_health >= 1 regardless. Both
  lower bounds must hold simultaneously, so take the larger one:
      dp[m-1][n-1] = max(1, 1 - dungeon[m-1][n-1])
- General case: the knight picks whichever of down/right needs less
  entering HP, then still enforces the floor of 1:
      dp[i][j] = max(1, min(dp[i+1][j], dp[i][j+1]) - dungeon[i][j])
- Padding trick (avoids special-casing the base case): pad dp to
  (rows+1) x (cols+1) with +inf everywhere, except the two virtual
  cells just past the destination corner (dp[rows][cols-1] and
  dp[rows-1][cols]), which are primed to 1. With that priming, the
  general recurrence applied at the destination itself naturally
  reduces to the base-case formula above - no separate branch needed.

Complexity Analysis:
---------------------
Time:  O(M*N) - every cell computed once, O(1) work per cell.
Space: O(M*N) for the padded dp table (could be optimized to O(N)
       with a single rolling row, not implemented here).
"""


class Solution:
    def calculateMinimumHP(self, dungeon):
        if not dungeon or not dungeon[0]:
            return 1

        rows, cols = len(dungeon), len(dungeon[0])
        dp = [[float("inf")] * (cols + 1) for _ in range(rows + 1)]

        dp[rows][cols - 1] = 1
        dp[rows - 1][cols] = 1

        for i in range(rows - 1, -1, -1):
            for j in range(cols - 1, -1, -1):
                dp[i][j] = max(1, min(dp[i + 1][j], dp[i][j + 1]) - dungeon[i][j])

        return dp[0][0]


if __name__ == "__main__":
    sol = Solution()

    assert sol.calculateMinimumHP([[-2, -3, 3], [-5, -10, 1], [10, 30, -5]]) == 7
    assert sol.calculateMinimumHP([[0]]) == 1
    assert sol.calculateMinimumHP([[5, 10, 1]]) == 1
    assert sol.calculateMinimumHP([[-1], [-2], [-3]]) == 7
    assert sol.calculateMinimumHP([[-5]]) == 6

    print("Example tests passed!")

    # ---- stress test vs brute-force ----
    import random

    def brute_force(dungeon):
        """Independent top-down formulation: at each cell, recursively
        find min HP needed to survive from here onward, trying both
        directions explicitly."""
        rows, cols = len(dungeon), len(dungeon[0])

        def helper(i, j):
            if i == rows - 1 and j == cols - 1:
                return max(1, 1 - dungeon[i][j])
            options = []
            if i + 1 < rows:
                options.append(helper(i + 1, j))
            if j + 1 < cols:
                options.append(helper(i, j + 1))
            needed = min(options) - dungeon[i][j]
            return max(1, needed)

        return helper(0, 0)

    def random_grid(max_dim):
        rows = random.randint(1, max_dim)
        cols = random.randint(1, max_dim)
        return [[random.randint(-20, 20) for _ in range(cols)] for _ in range(rows)]

    random.seed(2026)
    trials = 300
    for t in range(trials):
        grid = random_grid(6)
        expected = brute_force(grid)
        actual = sol.calculateMinimumHP(grid)
        assert expected == actual, f"trial {t}: expected={expected} actual={actual}"

    print(f"Stress test passed: {trials} trials.")

# https://leetcode.com/problems/house-robber-iii/
r"""
House Robber III

The thief has found himself a new place for his thievery again. There
is only one entrance to this area, called root. Besides the root, each
house has one and only one parent house. After a tour, the smart thief
realized that all houses in this place form a binary tree. It will
automatically contact the police if two directly-linked houses were
broken into on the same night.

Determine the maximum amount of money the thief can rob tonight
without alerting the police.

Example:
Input: root = [3,2,3,null,3,null,1]
Output: 7
Explanation: Maximum amount of money the thief can rob = 3 + 3 + 1 = 7.

Approach: Tree DP (post-order, single pass, no memoization needed).
- At any node, if you rob it, you can't use money from its direct
  children at all - but you CAN still use money from grandchildren
  (via the children's own "not robbed" results). If you don't rob it,
  each child is free to be robbed or not, whichever is better - so a
  single "best total for this subtree" number isn't enough; the
  parent specifically needs the children's "not robbed" value for its
  own "robbed" case.
- So each node returns a PAIR:
    robbed(n)     = n.val + not_robbed(left) + not_robbed(right)
    not_robbed(n) = max(robbed(left), not_robbed(left))
                    + max(robbed(right), not_robbed(right))
  Base case: robbed(None) = not_robbed(None) = 0.
  Final answer: max(robbed(root), not_robbed(root)).
- This is "DP" because of optimal substructure + an explicit 2-state
  recurrence per node (not because of memoization) - every subtree is
  visited exactly once (no overlapping subproblems, unlike array/
  interval DP), so nothing needs to be cached.
- Counterexample showing robbed(n) isn't always the better choice even
  with all-positive values: root=1 with a single child=100. robbed(root)
  = 1 + 0 = 1, but not_robbed(root) = max(100, 0) = 100 - skipping the
  low-value root to take the high-value child is far better.

Worked trace (Example 1 above), bottom-up:
        3
       / \
      2   3
       \    \
        3    1
- Leaf 3 (child of node 2): robbed=3+0+0=3, not_robbed=0+0=0 -> (3, 0)
- Node 2: left=None->(0,0), right=leaf 3->(3,0)
    robbed(2)     = 2 + not_robbed(left)=0 + not_robbed(right)=0 = 2
    not_robbed(2) = max(0,0) + max(3,0) = 3   (implicitly "skips" node
                    2 itself and takes the grandchild leaf 3 instead)
  -> (2, 3)
- Leaf 1 (child of node 3): -> (1, 0)
- Node 3 (right child of root): left=None->(0,0), right=leaf 1->(1,0)
    robbed(3)     = 3 + 0 + 0 = 3
    not_robbed(3) = max(0,0) + max(1,0) = 1
  -> (3, 1)
- Root 3: left=node 2->(2,3), right=node 3->(3,1)
    robbed(root)     = 3 + not_robbed(left)=3 + not_robbed(right)=1 = 7
    not_robbed(root) = max(2,3) + max(3,1) = 3 + 3 = 6
  -> (7, 6). Answer = max(7, 6) = 7.
  The subtlety: not_robbed(2)=3 isn't "0 from this subtree" - it
  silently reaches past node 2 to grab the grandchild leaf's value,
  because not_robbed always takes max(robbed(child), not_robbed(child))
  at every level. Each "not robbed" value can reach arbitrarily deep,
  picking whichever alternating layer is most profitable - not just a
  single flat "skip this level" decision.

Complexity Analysis (recursive, `rob`/`_rob_rec`):
---------------------------------------------------
Time:  O(N) - every node visited exactly once, O(1) work per node.
Space: O(H) for the recursion call stack, where H is the tree height
       - O(log N) for a balanced tree, O(N) worst case for a
       skewed/degenerate tree.

Iterative variants (avoid the call stack, trade it for explicit
structures - both still O(N) time / O(N) space overall, just with
bigger constants: O(3N) for `rob_it`, O(2N) for `rob_it_2`):

- `rob_it`: explicit stack + a `visited` set to simulate post-order
  (push a node once to expose it, a second time - after children are
  pushed - to process it once both children's results are ready,
  tracked via `visited`), plus a `dp` dict keyed by node storing each
  node's (robbed, not_robbed) pair.
- `rob_it_2`: simpler - no `visited` set needed. Do a normal
  "root, then push left, then push right" traversal with one stack,
  which naturally pops in "root, right, left" order; reversing that
  full list yields "left, right, root" - a valid post-order where
  every node's children already appear (and are computed) before it.
  Then a single reversed pass fills the same `dp` dict bottom-up.
"""


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


class Solution:
    def rob(self, root):
        robbed, not_robbed = self._rob_rec(root)
        return max(robbed, not_robbed)

    def _rob_rec(self, node):
        if not node:
            return 0, 0

        rob_left, not_rob_left = self._rob_rec(node.left)
        rob_right, not_rob_right = self._rob_rec(node.right)

        robbed = node.val + not_rob_left + not_rob_right
        not_robbed = max(rob_left, not_rob_left) + max(rob_right, not_rob_right)

        return robbed, not_robbed

    def rob_it(self, root):
        """Iterative, explicit stack + visited set to simulate
        post-order traversal."""
        if not root:
            return 0

        stack = [root]
        visited = set()
        dp = {None: (0, 0)}

        while stack:
            node = stack[-1]

            if node in visited:
                stack.pop()
                rob_left, not_rob_left = dp[node.left]
                rob_right, not_rob_right = dp[node.right]

                robbed = node.val + not_rob_left + not_rob_right
                not_robbed = max(rob_left, not_rob_left) + max(
                    rob_right, not_rob_right
                )
                dp[node] = robbed, not_robbed
            else:
                visited.add(node)
                if node.left:
                    stack.append(node.left)
                if node.right:
                    stack.append(node.right)

        return max(dp[root])

    def rob_it_2(self, root):
        """Iterative, no visited set: collect nodes via a
        root-left-right push order (pops as root-right-left), then
        reverse to get a valid post-order (left-right-root) and
        process in that order."""
        if not root:
            return 0

        pre_order = []
        stack = [root]
        while stack:
            node = stack.pop()
            pre_order.append(node)
            if node.left:
                stack.append(node.left)
            if node.right:
                stack.append(node.right)

        dp = {None: (0, 0)}
        for node in reversed(pre_order):
            rob_left, not_rob_left = dp[node.left]
            rob_right, not_rob_right = dp[node.right]

            robbed = node.val + not_rob_left + not_rob_right
            not_robbed = max(rob_left, not_rob_left) + max(rob_right, not_rob_right)
            dp[node] = robbed, not_robbed

        return max(dp[root])


def build_tree(vals):
    """Helper: build a binary tree from a level-order list (None for
    missing children), LeetCode-style."""
    if not vals or vals[0] is None:
        return None

    nodes = [None if v is None else TreeNode(v) for v in vals]
    kids = iter(nodes[1:])
    for node in nodes:
        if node:
            node.left = next(kids, None)
            node.right = next(kids, None)
    return nodes[0]


if __name__ == "__main__":
    sol = Solution()

    for method in (sol.rob, sol.rob_it, sol.rob_it_2):
        assert method(build_tree([3, 2, 3, None, 3, None, 1])) == 7
        assert method(build_tree([3, 4, 5, 1, 3, None, 1])) == 9
        assert method(build_tree([1, 100])) == 100  # counterexample
        assert method(None) == 0
        assert method(build_tree([5])) == 5

    print("Example tests passed (all 3 approaches)!")

    # ---- stress test vs independent top-down oracle ----
    import random

    def brute_force_rob(root):
        """Independent top-down formulation (not the pair-return
        trick): explicitly tries both choices at each node using a
        flag for whether the parent was robbed."""

        def helper(node, parent_robbed):
            if not node:
                return 0
            skip = helper(node.left, False) + helper(node.right, False)
            if parent_robbed:
                return skip
            rob = node.val + helper(node.left, True) + helper(node.right, True)
            return max(rob, skip)

        return helper(root, False)

    def random_tree(max_nodes):
        n = random.randint(0, max_nodes)
        if n == 0:
            return None
        nodes = [TreeNode(random.randint(1, 50)) for _ in range(n)]
        for i in range(1, n):
            parent = nodes[random.randint(0, i - 1)]
            if parent.left is None and random.random() < 0.5:
                parent.left = nodes[i]
            elif parent.right is None:
                parent.right = nodes[i]
            else:
                parent.left = nodes[i]
        return nodes[0]

    random.seed(42)
    trials = 300
    for t in range(trials):
        tree = random_tree(10)
        expected = brute_force_rob(tree)
        for method in (sol.rob, sol.rob_it, sol.rob_it_2):
            actual = method(tree)
            assert expected == actual, (
                f"trial {t}: method={method.__name__} "
                f"expected={expected} actual={actual}"
            )

    print(f"Stress test passed: {trials} trials x 3 approaches.")

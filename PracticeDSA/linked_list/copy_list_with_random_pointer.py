# https://leetcode.com/problems/copy-list-with-random-pointer/
"""
Copy List with Random Pointer

A linked list of length n is given such that each node contains an
additional random pointer, which could point to any node in the list,
or null.

Construct a deep copy of the list. The deep copy should consist of
exactly n brand new nodes, where each new node has its value set to
the value of its corresponding original node. Both the next and
random pointer of the new nodes should point to new nodes in the
copied list such that the pointers in the original list and copied
list represent the same list state. None of the pointers in the new
list should point to nodes in the original list.

Example:
Input: head = [[7,null],[13,0],[11,4],[10,2],[1,0]]
(each pair is [val, random_index], random_index None if no target)
Output: a deep copy with the same (val, random_index) structure.

Approach 1: Hash map (old_node -> new_node), two passes.
- Why a single pass fails: while copying node A, A.random may point to
  a node D that hasn't been created yet, so new_A.random can't be set
  immediately.
- Pass 1: walk the original list, create a new node per original node
  (value only), and record old_node -> new_node in a dict.
- Pass 2: walk the original list again; for each old_node, use the
  dict to translate old_node.next and old_node.random into their
  corresponding new-list equivalents.
- Time:  O(N) - two linear passes.
- Space: O(N) auxiliary - the dict holds one entry per node. (The
  output itself is also O(N), but that's unavoidable - the answer is
  required to be a full deep copy.)

Approach 2: O(1) auxiliary space via interleaving (classic trick).
- Instead of an external dict, use the list's own `next` pointers to
  store the old -> new mapping temporarily, by splicing each new node
  directly after its original: old1 -> new1 -> old2 -> new2 -> ...
- Pass 1: for each old_node, save original_next = old_node.next
  BEFORE overwriting it, then splice: old_node.next = new_node,
  new_node.next = original_next. Must advance the traversal pointer
  using original_next (the next ORIGINAL node), not old_node.next
  (which now points at the just-inserted copy) - otherwise you keep
  copying copies forever.
- Pass 2: for each old_node, set
  old_node.next.random = old_node.random.next if old_node.random else None,
  since the copy of any node sits immediately after it. The traversal
  pointer must skip directly to the next ORIGINAL node each iteration
  (two hops: old_node.next.next), not one hop at a time - one hop at
  a time lands on the just-created copy node and corrupts pointers
  when the loop body re-runs on it.
- Pass 3: de-interleave into two separate lists - one pointer walks
  the original nodes (restoring old_node.next to the next original
  node), a second, independently-advancing pointer walks the new
  nodes (advancing new_node.next to the next new node). Both pointers
  must each advance on every iteration; letting one pointer stay
  fixed while repeatedly doing `.next = .next.next` on it silently
  collapses/skips nodes in that list.
- Time:  O(N) - three linear passes (same complexity class as
  Approach 1, just a larger constant).
- Space: O(1) auxiliary (only the output list itself, O(N), which is
  unavoidable - no extra dict/array is used).
- Tradeoff: gives up some time-constant efficiency (3 passes vs 2,
  and more fiddly pointer bookkeeping) in exchange for dropping
  auxiliary space from O(N) to O(1). In practice, the hash-map
  version (Approach 1) is far more readable/maintainable and is the
  natural default; this version is mainly useful to recognize as an
  existing pattern, e.g. if space is explicitly constrained.
"""


class Node:
    def __init__(self, x, next=None, random=None):
        self.val = int(x)
        self.next = next
        self.random = random


class Solution:
    def copyRandomList(self, head):
        """Approach 1: hash map, two passes. O(N) time, O(N) aux space."""
        node_lookup = {}
        cur_node = head

        while cur_node:
            node_lookup[cur_node] = Node(cur_node.val)
            cur_node = cur_node.next

        new_head = None
        for old_node, new_node in node_lookup.items():
            new_node.next = node_lookup.get(old_node.next)
            new_node.random = node_lookup.get(old_node.random)
            if new_head is None:
                new_head = new_node

        return new_head

    def copyRandomListO1Space(self, head):
        """Approach 2: interleaving trick. O(N) time, O(1) aux space."""
        if not head:
            return None

        # Pass 1: interleave new_node right after each old_node.
        cur_node = head
        while cur_node:
            original_next = cur_node.next
            new_node = Node(cur_node.val)
            cur_node.next = new_node
            new_node.next = original_next
            cur_node = original_next

        # Pass 2: set random pointers using the interleaved structure.
        cur_node = head
        while cur_node:
            if cur_node.random:
                cur_node.next.random = cur_node.random.next
            cur_node = cur_node.next.next

        # Pass 3: de-interleave into two separate lists.
        new_head = head.next
        cur_node = head
        new_node = new_head
        while cur_node:
            cur_node.next = new_node.next
            cur_node = cur_node.next
            if new_node.next:
                new_node.next = new_node.next.next
                new_node = new_node.next

        return new_head


def build_list(vals, random_indices):
    """Helper: build a linked list from vals, with random_indices[i]
    giving the index (into vals) that node i's random pointer should
    point to, or None."""
    if not vals:
        return None
    nodes = [Node(v) for v in vals]
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
    for i, r in enumerate(random_indices):
        if r is not None:
            nodes[i].random = nodes[r]
    return nodes[0]


def flatten(head):
    """Helper: convert list back to (vals, random_indices) for
    comparison, using identity to figure out random target indices."""
    nodes = []
    node = head
    while node:
        nodes.append(node)
        node = node.next

    index_of = {id(n): i for i, n in enumerate(nodes)}
    vals = [n.val for n in nodes]
    random_indices = [
        index_of[id(n.random)] if n.random else None for n in nodes
    ]
    return vals, random_indices


if __name__ == "__main__":
    sol = Solution()

    vals1 = [7, 13, 11, 10, 1]
    random1 = [None, 0, 4, 2, 0]
    assert flatten(sol.copyRandomList(build_list(vals1, random1))) == (vals1, random1)
    assert flatten(sol.copyRandomListO1Space(build_list(vals1, random1))) == (vals1, random1)

    vals2 = [1, 2]
    random2 = [1, 1]
    assert flatten(sol.copyRandomList(build_list(vals2, random2))) == (vals2, random2)
    assert flatten(sol.copyRandomListO1Space(build_list(vals2, random2))) == (vals2, random2)

    assert sol.copyRandomList(None) is None
    assert sol.copyRandomListO1Space(None) is None

    print("Example tests passed!")

    # ---- stress test vs structural equivalence check ----
    import random as rnd

    def check_deep_copy(head, orig_vals, orig_random, method):
        copy_head = method(head)
        got_vals, got_random = flatten(copy_head)
        assert got_vals == orig_vals, (got_vals, orig_vals)
        assert got_random == orig_random, (got_random, orig_random)

        orig_nodes = set()
        node = head
        while node:
            orig_nodes.add(id(node))
            node = node.next

        node = copy_head
        while node:
            assert id(node) not in orig_nodes, "copy shares a node with original"
            node = node.next

    rnd.seed(42)
    trials = 200
    for t in range(trials):
        n = rnd.randint(0, 8)
        vals = [rnd.randint(1, 100) for _ in range(n)]
        random_indices = [
            rnd.choice(list(range(n)) + [None]) if n > 0 else None
            for _ in range(n)
        ]

        check_deep_copy(
            build_list(vals, random_indices), vals, random_indices,
            sol.copyRandomList,
        )
        check_deep_copy(
            build_list(vals, random_indices), vals, random_indices,
            sol.copyRandomListO1Space,
        )

    print(f"Stress test passed: {trials} trials (both approaches).")

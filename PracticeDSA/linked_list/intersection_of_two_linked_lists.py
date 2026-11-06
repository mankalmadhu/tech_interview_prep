# https://leetcode.com/problems/intersection-of-two-linked-lists/
"""
Intersection of Two Linked Lists

Given the heads of two singly linked-lists headA and headB, return
the node at which the two lists intersect. If the two linked lists
have no intersection at all, return None.

The intersection is defined by object identity, not value - the two
lists must share the exact same node objects from the intersection
point onward (not merely equal .val, since duplicate values can
occur anywhere in either list).

Example:
A: 4 -> 1 -> 8 -> 4 -> 5
               ^
B:      5 -> 6 -> 1 -> 8 -> 4 -> 5
(A and B share the node "8" onward) -> Output: node with val 8

Approach: two pointers, "switch heads" trick, O(1) extra space.
- Walk pa down A and pb down B simultaneously, one step at a time.
- Whenever a pointer falls off the end of its own list (becomes
  None), redirect it to the OTHER list's head instead of stopping.
- Why this converges: let k = length of A's unique prefix before the
  intersection, m = length of B's unique prefix, c = length of the
  shared tail. Then lenA = k+c, lenB = m+c. Pointer pa's total
  distance to reach the intersection (second encounter, after its
  redirect) is lenA + m = k+c+m. Pointer pb's total distance is
  lenB + k = m+c+k. These are equal - so pa and pb are GUARANTEED to
  land on the same node at the same step, which can only be the
  intersection node.
- If there's no intersection, c = 0 and the same argument shows both
  pointers become None at the same step (lenA+lenB for both) - so
  `pa is pb` naturally becomes True (both None), correctly signaling
  "no intersection" with no extra special-case check needed.
- Naively starting pa directly at headB (skipping A) does NOT work
  in general when lenA != lenB - it only coincidentally works when
  the lists are equal length, since each pointer needs to travel its
  OWN full list first to pick up the length-difference offset that
  makes the two total distances equal.

Complexity Analysis:
---------------------
Time:  O(M+N) - each pointer traverses its own list once, then at
       most the other list once (bounded by lenA+lenB total steps).
Space: O(1) - only two pointers, no auxiliary data structures.
"""


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class Solution:
    def getIntersectionNode(self, headA, headB):
        if not headA or not headB:
            return None

        pa, pb = headA, headB
        while pa is not pb:
            pa = headB if pa is None else pa.next
            pb = headA if pb is None else pb.next

        return pa


def build_list(vals):
    """Helper: build a singly linked list from a Python list of
    values, returning (head, list_of_nodes) for easy node lookup."""
    nodes = [ListNode(v) for v in vals]
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
    return (nodes[0] if nodes else None), nodes


if __name__ == "__main__":
    sol = Solution()

    tail_head, tail_nodes = build_list([8, 4, 5])
    a_head, a_nodes = build_list([4, 1])
    a_nodes[-1].next = tail_head
    b_head, b_nodes = build_list([5, 6, 1])
    b_nodes[-1].next = tail_head

    assert sol.getIntersectionNode(a_head, b_head) is tail_nodes[0]

    c_head, _ = build_list([1, 2, 3])
    d_head, _ = build_list([4, 5])
    assert sol.getIntersectionNode(c_head, d_head) is None

    assert sol.getIntersectionNode(None, b_head) is None

    full_head, full_nodes = build_list([1, 2, 3])
    assert sol.getIntersectionNode(full_head, full_head) is full_nodes[0]

    print("Example tests passed!")

    # ---- stress test vs independent brute-force oracle ----
    import random

    def brute_force(headA, headB):
        """Independent approach: collect all node ids from A into a
        set, then walk B looking for the first shared node."""
        seen = set()
        node = headA
        while node:
            seen.add(id(node))
            node = node.next
        node = headB
        while node:
            if id(node) in seen:
                return node
            node = node.next
        return None

    def random_case():
        """Randomly build two lists that either share a random-length
        tail or don't intersect at all."""
        intersect = random.random() < 0.7
        if intersect:
            tail_len = random.randint(0, 5)
            tail_head, tail_nodes = build_list(
                [random.randint(1, 50) for _ in range(tail_len)]
            )
            a_head, a_nodes = build_list(
                [random.randint(1, 50) for _ in range(random.randint(0, 5))]
            )
            b_head, b_nodes = build_list(
                [random.randint(1, 50) for _ in range(random.randint(0, 5))]
            )
            if a_nodes:
                a_nodes[-1].next = tail_head
            else:
                a_head = tail_head
            if b_nodes:
                b_nodes[-1].next = tail_head
            else:
                b_head = tail_head
            return a_head, b_head
        else:
            a_head, _ = build_list(
                [random.randint(1, 50) for _ in range(random.randint(0, 5))]
            )
            b_head, _ = build_list(
                [random.randint(1, 50) for _ in range(random.randint(0, 5))]
            )
            return a_head, b_head

    random.seed(55)
    trials = 300
    for t in range(trials):
        a_head, b_head = random_case()
        expected = brute_force(a_head, b_head)
        actual = sol.getIntersectionNode(a_head, b_head)
        assert expected is actual, f"trial {t}: expected={expected} actual={actual}"

    print(f"Stress test passed: {trials} trials.")

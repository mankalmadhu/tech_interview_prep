# https://leetcode.com/problems/reorder-list/
"""
Reorder List

You are given the head of a singly linked-list. The list can be
represented as: L0 -> L1 -> ... -> Ln-1 -> Ln

Reorder the list to be: L0 -> Ln -> L1 -> Ln-1 -> L2 -> Ln-2 -> ...

You may not modify the values in the list's nodes. Only nodes
themselves may be changed. Must be done in-place.

Example:
Input: head = [1,2,3,4]
Output: [1,4,2,3]

Input: head = [1,2,3,4,5]
Output: [1,5,2,4,3]

Approach: find middle -> reverse second half -> merge alternately.
- Conceptually: split the list into a first half (L0..Lk) and a
  second half (Lk+1..Ln), reverse the second half so it reads
  Ln..Lk+1, then interleave one node from each half at a time.
- Finding the split point: classic slow/fast two-pointer trick, but
  with `fast` starting one node ahead of `slow` (fast = head.next,
  slow = head) and the standard "while fast and fast.next" loop.
  This specific offset makes `slow` land on the LAST node of the
  first half for both even and odd total lengths:
    * n=4 (0,1,2,3): slow ends at index 1 -> first half [0,1],
      second half [2,3].
    * n=5 (0,1,2,3,4): slow ends at index 2 -> first half [0,1,2],
      second half [3,4] (the odd middle node stays in the first
      half, matching LC's own example: [1,2,3,4,5] -> [1,5,2,4,3]).
- Cut the list at slow (slow.next = None) to get two independent
  lists, reverse the second one in place (standard
  prev/cur_node-walks-forward reversal), then merge by alternating:
  for each step, save the next node of BOTH the forward list and the
  reversed list BEFORE rewiring their `.next` pointers - advancing
  either pointer using an already-overwritten `.next` silently drops
  nodes (this bit the first implementation attempt: advancing
  rev_node via rev_node.next after rev_node.next had already been
  reassigned to a first-half node collapsed the two lists onto the
  same node and lost a node from the final result).

Complexity Analysis:
---------------------
Time:  O(N) - three linear passes (find middle, reverse second half,
       merge), each O(N); constants don't change the complexity class.
Space: O(1) auxiliary - only pointer rewiring, no extra data
       structures.
"""


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class Solution:
    def reorderList(self, head):
        if not head or not head.next:
            return

        # Find the last node of the first half (fast starts one node
        # ahead of slow so this lands correctly for both parities).
        slow = head
        fast = head.next
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next

        second_head = slow.next
        slow.next = None
        rev_head = self._reverse(second_head)

        # Merge the two halves by alternating nodes.
        fwd_node = head
        rev_node = rev_head
        while fwd_node:
            fwd_next = fwd_node.next
            fwd_node.next = rev_node
            fwd_node = fwd_next

            if rev_node:
                rev_next = rev_node.next
                rev_node.next = fwd_next
                rev_node = rev_next

    def _reverse(self, head):
        prev = None
        cur_node = head
        while cur_node:
            next_node = cur_node.next
            cur_node.next = prev
            prev = cur_node
            cur_node = next_node
        return prev


def build_list(vals):
    nodes = [ListNode(v) for v in vals]
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
    return nodes[0] if nodes else None


def to_list(head):
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out


if __name__ == "__main__":
    sol = Solution()

    head1 = build_list([1, 2, 3, 4])
    sol.reorderList(head1)
    assert to_list(head1) == [1, 4, 2, 3]

    head2 = build_list([1, 2, 3, 4, 5])
    sol.reorderList(head2)
    assert to_list(head2) == [1, 5, 2, 4, 3]

    head3 = build_list([1])
    sol.reorderList(head3)
    assert to_list(head3) == [1]

    head4 = build_list([])
    sol.reorderList(head4)
    assert to_list(head4) == []

    print("Example tests passed!")

    # ---- stress test vs brute-force reordering ----
    import random

    def brute_force_reorder(vals):
        n = len(vals)
        result = []
        lo, hi = 0, n - 1
        toggle = True
        while lo <= hi:
            if toggle:
                result.append(vals[lo])
                lo += 1
            else:
                result.append(vals[hi])
                hi -= 1
            toggle = not toggle
        return result

    random.seed(42)
    trials = 300
    for t in range(trials):
        n = random.randint(0, 10)
        vals = [random.randint(1, 50) for _ in range(n)]
        head = build_list(vals)
        sol.reorderList(head)
        got = to_list(head)
        expected = brute_force_reorder(vals)
        assert got == expected, (
            f"trial {t}: vals={vals} got={got} expected={expected}"
        )

    print(f"Stress test passed: {trials} trials.")

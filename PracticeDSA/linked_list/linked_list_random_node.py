"""
LC 382 - Linked List Random Node

Given the head of a singly linked list of unknown length (you only have
`head`, no precomputed length, and you must treat it as a true single-pass
stream), implement `getRandom()` so every node's value is equally likely
to be returned, using O(1) extra space.

Technique: Reservoir Sampling (reservoir size k=1)
---------------------------------------------------
The naive approach -- dump every value into an array, then
`random.choice(array)` -- works but costs O(N) extra space. The point of
this exercise is the streaming technique that avoids that: you can only
look at each node once, in order, and must always have a valid "current
pick" after seeing any prefix of the stream, without knowing how many
more nodes are coming.

Core derivation (by induction on the number of nodes seen so far):
  - After seeing 1 node, you have no choice: pick it with probability 1.
  - After seeing 2 nodes, each must end up with probability 1/2. If you
    switch to the 2nd node with probability 1/2, then:
      - P(node 2 chosen) = 1/2                           (switched)
      - P(node 1 chosen) = 1 * (1 - 1/2) = 1/2            (kept)
    Both 1/2 -- correct.
  - In general, at the k-th node (k = count of nodes seen so far,
    including the current one), switch to it with probability 1/k.
    Inductive argument: assume after k-1 nodes every node has
    probability 1/(k-1). At step k:
      - P(node k chosen) = 1/k                                  (switched)
      - P(any earlier node i chosen) = (1/(k-1)) * (1 - 1/k)
                                      = (1/(k-1)) * ((k-1)/k) = 1/k
    So after k nodes, every node (including the new one) has
    probability exactly 1/k -- the invariant holds by induction.

This is the k=1 special case of the general "reservoir sampling"
algorithm (which keeps a reservoir of size r out of a stream of unknown
length, each element equally likely to end up in the reservoir).

Complexity: O(N) time per `getRandom()` call (must traverse the whole
list each time, since no length/array is cached), O(1) extra space.
"""

import random


class ListNode:
    def __init__(self, val, next=None):
        self.val = val
        self.next = next


class Solution:
    def __init__(self, head):
        self.head = head

    def getRandom(self):
        chosen = None
        cur = self.head
        k = 1
        while cur:
            if random.random() < (1.0 / k):
                chosen = cur
            cur = cur.next
            k += 1

        return chosen.val

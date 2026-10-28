# https://leetcode.com/problems/lru-cache/
"""
LRU Cache

Design a data structure that follows the constraints of a Least
Recently Used (LRU) cache.

Implement the LRUCache class:
- LRUCache(int capacity) Initialize the LRU cache with positive size
  capacity.
- int get(int key) Return the value of the key if the key exists,
  otherwise return -1.
- void put(int key, int value) Update the value of the key if the
  key exists. Otherwise, add the key-value pair to the cache. If the
  number of keys exceeds the capacity from this operation, evict the
  least recently used key.

The functions get and put must each run in O(1) average time
complexity.

Approach: Hash Map + Doubly Linked List (DLL).
- The dict maps key -> node directly (not just the raw value), so a
  node can be located in O(1) and then unlinked/relinked in O(1)
  using its own prev/next pointers (no search needed).
- The DLL maintains access-order recency, independent of what the
  keys/values represent: head sentinel -> most-recently-used ...
  least-recently-used <- tail sentinel. Sentinels avoid None-checks
  at the boundaries.
- Each node stores its own key (not just the value) so that on
  eviction (removing the node just before the tail sentinel), the
  matching entry can also be removed from the dict in O(1).
- Two small composable primitives do all the pointer work:
    _remove(node)     - unlinks node from wherever it currently sits
                         (assumes it is already linked in the list).
    _add_to_front(node) - splices node in right after head (assumes
                         it is not currently linked anywhere).
  get() calls _remove + _add_to_front to promote an accessed node to
  most-recently-used. put() calls _add_to_front for a brand-new
  node, or _remove + _add_to_front after removing an existing node
  for an update (reusing the same two primitives instead of
  duplicating pointer-manipulation logic). Capacity eviction (when
  the key is new and the cache is already full) also reuses _remove
  on the LRU node (tail.prev) before popping it from the dict.

Complexity Analysis:
---------------------
Time:  O(1) for both get and put - dict gives O(1) node lookup, and
       all list operations (remove/insert) touch only a fixed number
       of pointers regardless of cache size.
Space: O(N) where N is capacity - one dict entry + one DLL node per
       cached key.

Note: a hand-rolled hash map + DLL is what Python's OrderedDict
already implements internally (move_to_end + popitem(last=False)
give the same O(1) LRU semantics) - in practice, OrderedDict would
be the pragmatic choice; this is the from-scratch version for
interview purposes.
"""


class Node:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.head = Node(None, None)
        self.tail = Node(None, None)
        self.head.next = self.tail
        self.tail.prev = self.head

    def get(self, key):
        node = self.cache.get(key)

        if node:
            self._remove(node)
            self._add_to_front(node)

        return node.value if node else -1

    def put(self, key, value):
        if (key not in self.cache) and (len(self.cache) == self.capacity):
            evict_node = self.tail.prev
            self._remove(evict_node)
            self.cache.pop(evict_node.key)

        if key in self.cache:
            del_node = self.cache.pop(key)
            self._remove(del_node)

        new_node = Node(key, value)
        self._add_to_front(new_node)
        self.cache[key] = new_node

    def _remove(self, node):
        prev_node = node.prev
        next_node = node.next

        prev_node.next = next_node
        next_node.prev = prev_node

    def _add_to_front(self, node):
        old_first = self.head.next

        node.prev = self.head
        node.next = old_first

        self.head.next = node
        old_first.prev = node


if __name__ == "__main__":
    cache = LRUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1
    cache.put(3, 3)  # evicts key 2
    assert cache.get(2) == -1
    cache.put(4, 4)  # evicts key 1
    assert cache.get(1) == -1
    assert cache.get(3) == 3
    assert cache.get(4) == 4

    print("Example tests passed!")

    # ---- stress test vs independent reference (OrderedDict-based LRU) ----
    import random
    from collections import OrderedDict

    class ReferenceLRU:
        def __init__(self, capacity):
            self.capacity = capacity
            self.od = OrderedDict()

        def get(self, key):
            if key not in self.od:
                return -1
            self.od.move_to_end(key)
            return self.od[key]

        def put(self, key, value):
            if key in self.od:
                self.od.move_to_end(key)
            self.od[key] = value
            if len(self.od) > self.capacity:
                self.od.popitem(last=False)

    random.seed(42)
    trials = 200
    for t in range(trials):
        capacity = random.randint(1, 5)
        cache = LRUCache(capacity)
        ref = ReferenceLRU(capacity)
        ops = random.randint(20, 80)
        for _ in range(ops):
            key = random.randint(1, 8)
            if random.random() < 0.5:
                expected = ref.get(key)
                actual = cache.get(key)
                assert expected == actual, (
                    f"trial {t}: get({key}) expected={expected} actual={actual}"
                )
            else:
                value = random.randint(1, 100)
                ref.put(key, value)
                cache.put(key, value)

    print(f"Stress test passed: {trials} trials.")

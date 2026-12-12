# https://leetcode.com/problems/lfu-cache/
"""
LFU Cache

Design and implement a data structure for a Least Frequently Used
(LFU) cache.

Implement the LFUCache class:
- LFUCache(int capacity) Initializes the object with the capacity of
  the data structure.
- int get(int key) Gets the value of the key if present, otherwise
  returns -1.
- void put(int key, int value) Update the value of key if present,
  or inserts the key value pair. When the cache reaches its
  capacity, it should invalidate and remove the least frequently
  used key before inserting a new item. When there is a tie (two or
  more keys with the same frequency), the least recently used key
  among them is invalidated.

The functions get and put must each run in O(1) average time
complexity.

Approach: Hash Map (key -> node) + per-frequency Doubly Linked List
buckets + a tracked min_freq.
- Each node stores its own frequency count directly (node.freq),
  alongside key/value/prev/next (same shape as LRUCache's Node, plus
  one field).
- freq_map maps frequency -> (head, tail) sentinel pair for that
  frequency's own DLL "bucket". A node moves between buckets over
  its lifetime as its frequency increases, but each bucket's
  internal ordering is pure recency (most-recently-used at the
  front), exactly like LRUCache's single global list - this is what
  gives the LRU tie-break "for free" within a frequency.
- min_freq is tracked explicitly rather than derived by scanning or
  sorting freq_map's keys, because a node's frequency only ever
  increases by exactly 1 per access: on a brand-new key, min_freq
  resets to 1; otherwise min_freq only needs to advance by 1, and
  only when the bucket it currently points at becomes empty (no
  bucket can exist strictly between min_freq and min_freq + 1).
- Two helpers, analogous to LRUCache's _remove/_add_to_front, do the
  bucket plumbing:
    _clean_up_node(node)        - unlinks node from its current
                                   bucket (via _remove) and, if that
                                   bucket is now empty, deletes it
                                   and bumps min_freq when it was the
                                   min bucket.
    _setup_node_at_bucket_front(node) - splices node into the front
                                   of the bucket matching its
                                   *current* node.freq (creating the
                                   bucket if needed).
  get() bumps node.freq by 1, in between calling _clean_up_node
  (reads the *old* freq) and _setup_node_at_bucket_front (reads the
  *new* freq). put()'s "key already exists" path follows the same
  clean-up-then-bump-then-reinsert sequence; a brand-new key skips
  clean-up entirely and inserts straight at freq 1. Capacity
  eviction (new key, cache full) reuses _clean_up_node on the LRU
  node at the tail of the min_freq bucket before popping it from the
  dict - the min_freq value chosen there doesn't need to be correct,
  since the insertion that immediately follows always resets it to 1
  (eviction only ever happens for a brand-new key).

Complexity Analysis:
---------------------
Time:  O(1) for both get and put - dict gives O(1) node lookup, and
       all bucket operations touch only a fixed number of pointers
       regardless of cache size or frequency magnitude.
Space: O(N) where N is capacity. freq_map can never hold more than N
       nodes or more than N buckets in total, no matter the
       put/get sequence or how large individual frequency values
       grow, because each of the N cached items occupies exactly one
       bucket slot at any instant.
"""


from collections import OrderedDict, defaultdict


class Node:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None
        self.freq = None


class LFUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.min_freq = 0
        self.freq_map = {}

    def get(self, key):
        node = self.cache.get(key)

        if not node:
            return -1

        self._clean_up_node(node)
        node.freq += 1
        self._setup_node_at_bucket_front(node)
        return node.value

    def put(self, key, value):
        if (key not in self.cache) and (len(self.cache) == self.capacity):
            bucket_tail = self.freq_map[self.min_freq][1]
            evict_node = bucket_tail.prev
            self.cache.pop(evict_node.key)
            self._clean_up_node(evict_node)

        new_node = Node(key, value)

        if key in self.cache:
            del_node = self.cache.pop(key)
            self._clean_up_node(del_node)
            new_node.freq = del_node.freq + 1
        else:
            self.min_freq = 1
            new_node.freq = 1

        self._setup_node_at_bucket_front(new_node)
        self.cache[key] = new_node

    def _setup_node_at_bucket_front(self, new_node):
        if new_node.freq not in self.freq_map:
            self.freq_map[new_node.freq] = self._build_bucket_sentinel_nodes()

        self._add_to_front(self.freq_map[new_node.freq][0], new_node)

    def _clean_up_node(self, node):
        cur_freq = node.freq
        self._remove(node)
        if self._is_empty_bucket_node_list(self.freq_map[cur_freq][0]):
            del self.freq_map[cur_freq]
            if self.min_freq == cur_freq:
                self.min_freq += 1

    def _build_bucket_sentinel_nodes(self):
        head = Node(None, None)
        tail = Node(None, None)
        head.next = tail
        tail.prev = head
        return head, tail

    def _is_empty_bucket_node_list(self, node):
        return not node.key and not node.next.key

    def _remove(self, node):
        prev_node = node.prev
        next_node = node.next

        prev_node.next = next_node
        next_node.prev = prev_node

    def _add_to_front(self, head, node):
        old_first = head.next

        node.prev = head
        node.next = old_first

        head.next = node
        old_first.prev = node


class LFUCacheOrderedDict:
    """
    Same O(1) get/put LFU design as LFUCache above, but each
    per-frequency bucket is a `collections.OrderedDict` (key -> None,
    used as an ordered set) instead of a hand-rolled DLL. Insertion
    order within a bucket gives the LRU tie-break for free, exactly
    like the DLL bucket's head/tail ordering, just via
    OrderedDict.popitem(last=False)/pop(key) instead of manual
    prev/next pointer surgery.
    """

    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.min_freq = 0
        self.freq_lookup = defaultdict(OrderedDict)

    def get(self, key):
        node = self.cache.get(key)

        if not node:
            return -1

        self._bump_freq(node)
        return node.value

    def put(self, key, value):
        if (key not in self.cache) and (len(self.cache) == self.capacity):
            evict_key, _ = self.freq_lookup[self.min_freq].popitem(last=False)
            self.cache.pop(evict_key)

        new_node = Node(key, value)

        if key in self.cache:
            del_node = self.cache.pop(key)
            bucket = self.freq_lookup[del_node.freq]
            bucket.pop(key)
            if self.min_freq == del_node.freq and not bucket:
                self.min_freq += 1
            new_node.freq = del_node.freq + 1
        else:
            new_node.freq = 1
            self.min_freq = 1

        self.cache[key] = new_node
        self.freq_lookup[new_node.freq][key] = None

    def _bump_freq(self, node):
        bucket = self.freq_lookup[node.freq]
        bucket.pop(node.key)
        if self.min_freq == node.freq and not bucket:
            self.min_freq += 1
        node.freq += 1
        self.freq_lookup[node.freq][node.key] = None


if __name__ == "__main__":
    cache = LFUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1       # freq(1)=2
    cache.put(3, 3)                # evicts key 2 (freq(2)=1 is the min)
    assert cache.get(2) == -1
    assert cache.get(3) == 3       # freq(3)=2
    cache.put(4, 4)                # evicts key 1 (freq(1)=2, freq(3)=2, tie -> 1 is LRU)
    assert cache.get(1) == -1
    assert cache.get(3) == 3
    assert cache.get(4) == 4

    print("Example tests passed!")

    # ---- stress test vs independent reference LFU ----
    import random
    import itertools

    class ReferenceLFU:
        def __init__(self, capacity):
            self.capacity = capacity
            self.value = {}
            self.freq = {}
            self.clock = itertools.count()
            self.last_used = {}

        def _touch(self, key):
            self.freq[key] += 1
            self.last_used[key] = next(self.clock)

        def get(self, key):
            if key not in self.value:
                return -1
            self._touch(key)
            return self.value[key]

        def put(self, key, value):
            if self.capacity <= 0:
                return
            if key in self.value:
                self.value[key] = value
                self._touch(key)
                return
            if len(self.value) >= self.capacity:
                evict_key = min(
                    self.value, key=lambda k: (self.freq[k], self.last_used[k])
                )
                del self.value[evict_key]
                del self.freq[evict_key]
                del self.last_used[evict_key]
            self.value[key] = value
            self.freq[key] = 1
            self.last_used[key] = next(self.clock)

    random.seed(42)
    trials = 200
    for t in range(trials):
        capacity = random.randint(1, 5)
        cache = LFUCache(capacity)
        ref = ReferenceLFU(capacity)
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

    # ---- same checks against the OrderedDict-bucket variant ----
    cache = LFUCacheOrderedDict(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1
    cache.put(3, 3)
    assert cache.get(2) == -1
    assert cache.get(3) == 3
    cache.put(4, 4)
    assert cache.get(1) == -1
    assert cache.get(3) == 3
    assert cache.get(4) == 4

    print("LFUCacheOrderedDict example tests passed!")

    for t in range(trials):
        capacity = random.randint(1, 5)
        cache = LFUCacheOrderedDict(capacity)
        ref = ReferenceLFU(capacity)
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

    print(f"LFUCacheOrderedDict stress test passed: {trials} trials.")

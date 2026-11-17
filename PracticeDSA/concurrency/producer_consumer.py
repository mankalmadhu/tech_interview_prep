"""
Bounded-Buffer Producer-Consumer.

A shared buffer with fixed capacity N. Producer threads call put(item) to
add items; consumer threads call get() to remove and return items.

Constraints:
  - put() must BLOCK if the buffer is currently full (wait until a consumer
    makes room).
  - get() must BLOCK if the buffer is currently empty (wait until a
    producer adds something).

Design: single threading.Condition (lock + wait/notify_all) guarding the
shared buffer (a deque works well). Both put() and get() use the SAME
condition and wake everyone via notify_all() after mutating the buffer --
each waiter rechecks its OWN predicate in a while-loop before proceeding
(the standard safe pattern discussed: single shared condition is only safe
with notify_all(), never notify(), since notify() risks waking the "wrong
population" of waiter type and causing a lost wakeup).

Correctness discussion:
  - No deadlock: Condition.wait() ATOMICALLY releases the lock while
    sleeping (and re-acquires it before returning). If it didn't, a blocked
    producer holding the lock would prevent any consumer from ever calling
    get() to free space -- a real deadlock. Combined with "full" and
    "empty" being mutually exclusive predicates (given capacity > 0),
    there's no circular wait possible.
  - Memory bound: a fast producer's throughput is capped by `capacity` --
    put() blocking once the buffer is full IS the backpressure mechanism.
    Same pattern as Go's bounded channels or Kafka consumer lag (from the
    FinSync system-design discussions) -- backpressure via a bounded
    buffer, not unbounded queueing.
"""

import random
import threading
import time
from collections import deque


class BoundedBuffer:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = deque()
        self.cond = threading.Condition()

    def put(self, item) -> None:
        with self.cond:
            while len(self.buffer) >= self.capacity:
                self.cond.wait()

            self.buffer.append(item)
            self.cond.notify_all()

    def get(self):
        with self.cond:
            while len(self.buffer) == 0:
                self.cond.wait()
            item = self.buffer.popleft()
            self.cond.notify_all()
            return item


_SENTINEL = object()  # poison pill: tells a consumer to stop


def run_stress_test(
    capacity=3, num_producers=3, num_consumers=3, items_per_producer=20
):
    """Each producer pushes a unique sequence of ints; consumers drain them.
    Verifies: no item lost, no item duplicated, no item fabricated. Uses
    the standard poison-pill shutdown pattern -- since get() blocks
    indefinitely when the buffer is empty, consumers can't safely poll an
    external stop flag while blocked; instead, one sentinel per consumer is
    pushed through the SAME buffer after producers finish, guaranteeing
    each consumer eventually receives exactly one shutdown signal via the
    same put()/get() ordering guarantees already being tested."""
    buf = BoundedBuffer(capacity)
    produced = []
    consumed = []
    produced_lock = threading.Lock()
    consumed_lock = threading.Lock()

    total_items = num_producers * items_per_producer

    def producer(pid):
        for i in range(items_per_producer):
            item = (pid, i)
            buf.put(item)
            with produced_lock:
                produced.append(item)
            time.sleep(0.0005 * random.random())

    def consumer():
        while True:
            item = buf.get()
            if item is _SENTINEL:
                return
            with consumed_lock:
                consumed.append(item)

    producers = [
        threading.Thread(target=producer, args=(pid,)) for pid in range(num_producers)
    ]
    consumers = [threading.Thread(target=consumer) for _ in range(num_consumers)]

    for c in consumers:
        c.start()
    for p in producers:
        p.start()

    for p in producers:
        p.join(timeout=10)

    for _ in range(num_consumers):
        buf.put(_SENTINEL)

    for c in consumers:
        c.join(timeout=10)

    assert len(produced) == total_items, (
        f"expected {total_items} produced, got {len(produced)}"
    )
    assert sorted(consumed) == sorted(produced), (
        "consumed set doesn't match produced set (lost/duplicated/fabricated item)"
    )
    print(f"OK: {total_items} items produced and consumed exactly once each.")


if __name__ == "__main__":
    for trial in range(10):
        run_stress_test()
    print("All 10 stress trials passed.")

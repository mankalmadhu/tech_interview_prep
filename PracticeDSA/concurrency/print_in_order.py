"""
Print In Order (LC 1114).

Three threads call foo.first(printFirst), foo.second(printSecond),
foo.third(printThird) respectively -- in ARBITRARY start order (you do not
control the driver code that starts the threads). Guarantee the printed
output is always "first" -> "second" -> "third", regardless of which thread
the OS scheduler actually runs first.

Design: a single threading.Condition (lock + wait/notify) plus boolean
state flags. Each method:
  - acquires the condition
  - waits (in a while-loop predicate check, not a bare if -- same reasoning
    as Java's wait() needing a loop for spurious wakeups / multiple waiters)
    until its required predecessor flag is set
  - does its print
  - sets its own "done" flag and notifies all waiters
  - releases the condition

Note: third() only needs to wait on second_done (not first_done directly) --
second()'s own wait on first_done already guarantees first() completed
before second_done gets set, so checking second_done is sufficient by
transitivity.

Correctness discussion (concurrency problems are judged on correctness
properties, not Big-O):
  - Deadlock-free by construction: the wait-dependency graph is a strict,
    acyclic chain (third -> second -> first). Deadlock requires a circular
    wait (a cycle in the wait-for graph); no cycle is possible here given
    this shape, so it's structurally ruled out, not just empirically true.
  - notify_all() (not notify()) is required because all three methods share
    ONE Condition object -- notify() could wake the wrong waiter (e.g. wake
    third() instead of second()), and since third's predicate (second_done)
    is still false, it would just go back to sleep while second() is never
    woken -- a real deadlock.
  - `while` (not `if`) around the wait is required for the same reason: a
    notify_all() wakes every waiter, including ones whose predicate isn't
    satisfied yet; only a re-checked loop condition prevents a spurious
    wakeup from being treated as "my turn."
  - No starvation risk in this design: starvation means a thread that's
    *ready to proceed* gets unfairly denied a turn (e.g. via lock "barging"
    under an unfair lock policy, or OS priority scheduling always favoring
    other threads). Here, a blocked thread is never falsely ready -- it has
    a genuine causal dependency not yet satisfied, so there's nothing being
    unfairly withheld.
"""

import random
import threading
import time


class Foo:
    def __init__(self):
        self.cond = threading.Condition()
        self.first_done = False
        self.second_done = False

    def first(self, printFirst) -> None:
        with self.cond:
            printFirst()
            self.first_done = True
            self.cond.notify_all()

    def second(self, printSecond) -> None:
        with self.cond:
            while not self.first_done:
                self.cond.wait()
            printSecond()
            self.second_done = True
            self.cond.notify_all()

    def third(self, printThird) -> None:
        with self.cond:
            while not self.second_done:
                self.cond.wait()
            printThird()


def run_once(start_order):
    """Runs one trial with threads started in the given order
    (a permutation of ['first', 'second', 'third']). Returns the
    captured output list."""
    foo = Foo()
    output = []
    lock = threading.Lock()

    def make_printer(word):
        def _printer():
            with lock:
                output.append(word)

        return _printer

    target_map = {
        "first": lambda: foo.first(make_printer("first")),
        "second": lambda: foo.second(make_printer("second")),
        "third": lambda: foo.third(make_printer("third")),
    }

    threads = [threading.Thread(target=target_map[name]) for name in start_order]
    # Shuffle start timing slightly to increase scheduler interleaving chances
    for t in threads:
        t.start()
        time.sleep(0.0001 * random.random())
    for t in threads:
        t.join(timeout=5)

    return output


if __name__ == "__main__":
    import itertools

    trials = 0
    for perm in itertools.permutations(["first", "second", "third"]):
        for _ in range(50):  # repeat each start-order permutation many times
            result = run_once(list(perm))
            assert result == ["first", "second", "third"], (
                f"start_order={perm} produced {result}"
            )
            trials += 1

    print(f"All {trials} trials passed across all start-order permutations.")

"""
Digit DP: Count of Numbers with Digit Sum Equal to Target.

Given N (a non-negative integer) and target_sum, count how many integers
x in [0, N] have digits summing to exactly target_sum.

This is a SINGLE-PASS digit sum (sum the digits once), NOT a digital root
(no repeated summation). E.g. 59 -> 5+9=14, NOT reduced further to 1+4=5.

Named technique (Digit DP) -- recall-based, not first-principles derivation.
Core mechanism (traced through examples N=325, N=13, N=49):
  - Build candidate numbers digit-by-digit, most-significant digit first.
  - `tight`: are all digits placed so far EXACTLY equal to N's digits at
    those positions? If tight, this position's digit is capped at N's
    actual digit there (can't go higher or you'd exceed N). If not tight,
    you're already strictly below N, so every remaining digit is free (0-9).
  - Going below N's digit at any position permanently flips tight -> False
    for all remaining positions (any completion from here is already < N).
  - Matching N's digit exactly keeps tight == True for the next position.
  - State to memoize: (position, remaining_sum, tight) -- in practice only
    memoize when NOT tight (the tight path is a single unique prefix per
    call anyway, so there's no reuse benefit from memoizing it).

Complexity: O(D x S) where D = number of digits in N, S = target_sum.
Memoized (non-tight) states = D x S, each doing O(10) transition work.
The tight=True path only ever follows one prefix of length D (no reuse
possible, hence not memoized), adding O(10 x D) -- dominated by the
O(D x S) term. Brute force is O(N) (iterate every integer and sum its
digits), which is exponential in D (N ~ 10^D) -- for N = 10^18, that's
the difference between ~10^18 iterations and ~D*S ~ a few thousand.

Rating: 3/5 (recall-based named technique, not first-principles pattern).
"""

import random


def count_with_digit_sum(N, target_sum) -> int:
    memo = {}
    digits = str(N)
    return solve(0, target_sum, True, digits, memo)


def solve(pos, rem_sum, tight, digits, memo):

    if rem_sum < 0:
        return 0
    if pos == len(digits):
        return 1 if rem_sum == 0 else 0
    if not tight and (pos, rem_sum) in memo:
        return memo[(pos, rem_sum)]

    limit = int(digits[pos]) if tight else 9
    total = 0

    for d in range(0, limit + 1):
        total += solve(pos + 1, rem_sum - d, (tight and d == limit), digits, memo)

    if not tight:
        memo[(pos, rem_sum)] = total

    return total


def brute_force(N: int, target_sum: int) -> int:
    count = 0
    for x in range(0, N + 1):
        if sum(int(c) for c in str(x)) == target_sum:
            count += 1
    return count


if __name__ == "__main__":
    # Worked examples from our trace
    assert count_with_digit_sum(20, 3) == 2, "expected 2 (numbers 3, 12)"
    assert count_with_digit_sum(9, 5) == 1, "expected 1 (number 5)"
    assert count_with_digit_sum(100, 1) == 3, "expected 3 (numbers 1, 10, 100)"
    assert count_with_digit_sum(13, 2) == 2, "expected 2 (numbers 2, 11)"
    print("Worked examples passed.")

    # Stress test against brute force oracle
    random.seed(42)
    for _ in range(200):
        N = random.randint(0, 2000)
        target = random.randint(0, 30)
        got = count_with_digit_sum(N, target)
        want = brute_force(N, target)
        assert got == want, f"N={N}, target={target}: got {got}, want {want}"

    print("All 200 stress trials passed.")

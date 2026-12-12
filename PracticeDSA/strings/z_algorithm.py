"""
Z-Algorithm

Given a string S, compute the Z-array where Z[i] = length of the
longest substring starting at index i that matches a prefix of S.
(Z[0] is conventionally left as 0; not meaningful for matching.)

Classic use: pattern matching via `pattern + '#' + text`, scanning
the Z-array for any index with Z[i] == len(pattern) -- a direct
alternative to KMP's failure-function fallback scan.

Relationship to KMP's lps array (see strings/first_occurrence_string.py):
  - lps[i] asks about ONE substring's self-similarity: does the proper
    suffix of S[0..i] match its own proper prefix?
  - Z[i] asks about a direct two-pointer comparison: how far does
    S[i..] match S[0..] (the whole string's prefix), starting fresh
    from position i?

Core trick (O(n), amortized): maintain a window [L, R] = the
rightmost "Z-box" found so far, where S[L..R] is known to match a
prefix of S. For a new index i:
  - If i is outside the window (i > R): no prior work to reuse --
    brute-force compare S[0..] against S[i..] from scratch.
  - If i is inside the window (i <= R): let k = i - L be the
    "mirror" position inside the already-matched prefix. Z[k] tells
    us how far S[k..] matched S[0..] -- by the window's own
    definition, S[i..] mirrors S[k..] for at least (R - i + 1)
    characters. So:
      - If Z[k] < R - i + 1 (mirror's match stays fully inside the
        window): the mirror match can't have been artificially cut
        short by the window boundary, so it's exact -- just copy
        Z[i] = Z[k], no comparisons needed.
      - Otherwise (Z[k] >= R - i + 1): the mirror match reaches (or
        would reach) the window boundary, so it might extend further
        beyond R -- must re-verify character-by-character starting
        at R itself (never re-checking anything before R).

Because R only ever moves forward across the entire run (never
resets backward), the total work across all brute-force/re-verify
comparisons is O(n) amortized, not O(n^2).

Complexity: O(N) time (amortized), O(N) space (the Z-array itself).
"""


def z_array(s):
    n = len(s)
    z = [0] * n
    L, R = 0, 0

    for i in range(1, n):
        if i > R:
            L = i
            R = i
            while R < n and s[R - L] == s[R]:
                R += 1
            z[i] = R - L
            R -= 1
        else:
            k = i - L
            if z[k] < R - i + 1:
                z[i] = z[k]
            else:
                L = i
                while R < n and s[R - L] == s[R]:
                    R += 1
                z[i] = R - L
                R -= 1

    return z


def z_arr_2(s):
    """
    Equivalent to z_array above, but unifies the "i > R" (outside
    window) and "i <= R, needs extension" (cap is the limiting
    factor) cases into a single unconditional while loop, instead of
    branching on them separately.

    z[i] = min(z[i - l], r - i + 1)   -- same baseline candidate as
                                         z_array, when i <= r.
    while s[z[i]] == s[i + z[i]]: z[i] += 1
                                      -- ALWAYS attempt to extend,
                                         regardless of which branch
                                         produced the candidate.

    Why the unconditional attempt is still correct (not just "works
    anyway"): if the candidate came from z[i - l] and was strictly
    less than the cap (r - i + 1), that means the self-comparison
    inside the prefix hit a mismatch before reaching the window
    boundary. By the window invariant (s[l..r] mirrors s[0..r-l]),
    that same mismatch reproduces live at s[i + z[i]] vs s[z[i]], so
    the while loop's first comparison fails immediately -- 0 extra
    iterations, no correctness risk, just a wasted O(1) check. Only
    when the cap was the limiting factor (or i was outside the
    window entirely, z[i] starting at 0) does the loop do genuine
    new work.

    Also note: s[z[i]] indexes into the STRING s (not the z-array) --
    z[i] is just an integer counter/offset at that point, playing the
    same role `k` plays in the brute-force two-pointer version
    (`while s[k] == s[i + k]: k += 1`), just folded directly into the
    z[i] slot instead of a separate variable.
    """
    n = len(s)
    z = [0] * n
    l, r = 0, 0

    for i in range(1, n):
        if i <= r:
            z[i] = min(z[i - l], r - i + 1)
        while i + z[i] < n and s[z[i]] == s[i + z[i]]:
            z[i] += 1
        if z[i] > 0 and i + z[i] - 1 > r:
            l, r = i, i + z[i] - 1

    return z


def z_search(pattern, text):
    """Return all starting indices in `text` where `pattern` occurs,
    using the Z-array of pattern + '#' + text."""
    if not pattern:
        return []
    combined = pattern + "#" + text
    z = z_array(combined)
    m = len(pattern)
    result = []
    for i in range(m + 1, len(combined)):
        if z[i] == m:
            result.append(i - m - 1)
    return result


if __name__ == "__main__":
    assert z_array("aaaaa") == [0, 4, 3, 2, 1]
    assert z_arr_2("aaaaa") == [0, 4, 3, 2, 1]
    assert z_search("aab", "aabxaabxcaabxaabxay") == [0, 4, 9, 13]

    print("Example tests passed!")

    # ---- z_arr_2 equivalence check vs z_array (independent review impl) ----
    import random

    random.seed(42)
    alphabet = "ab"
    trials = 300
    for t in range(trials):
        s = "".join(random.choice(alphabet) for _ in range(random.randint(1, 20)))
        expected = z_array(s)
        actual = z_arr_2(s)
        assert expected == actual, (
            f"trial {t}: s={s!r} z_array={expected} z_arr_2={actual}"
        )

    print(f"z_arr_2 equivalence check passed: {trials} trials.")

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

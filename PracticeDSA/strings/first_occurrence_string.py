# https://leetcode.com/problems/find-the-index-of-the-first-occurrence-in-a-string/
"""
Find the Index of the First Occurrence in a String

Given two strings needle and haystack, return the index of the
first occurrence of needle in haystack, or -1 if needle is not part
of haystack.

Two approaches below - both scan haystack (length N) left-to-right
exactly once, never rewinding, but differ in how they avoid
re-comparing text already examined.

1) solve (Rabin-Karp, rolling hash):
   - Compute hash(needle) once.
   - Slide a window of len(needle) across haystack, maintaining a
     rolling hash in O(1) per shift:
       new_hash = (old_hash - code(dropped_char) * base^(M-1))
                  * base + code(new_char)
     (all arithmetic taken modulo a fixed prime to keep hash values
     bounded.)
   - Whenever a window's hash matches needle's hash, do a final
     character-by-character comparison to confirm (hash collisions
     are possible - a hash match is a candidate, not a guarantee).

2) solve_kmp (Knuth-Morris-Pratt, LPS/failure-function based):
   - Precompute the LPS array for needle: lps[j] = length of the
     longest proper prefix of needle[0:j+1] that is also a suffix of
     it. Built in O(M) by reusing previously computed lps values on
     mismatch (conceptually: needle matched against itself).
   - Scan haystack with a text pointer i (never moves backward) and
     a pattern pointer j. On a match, advance both. On a mismatch
     with j > 0, fall back to j = lps[j-1] (reusing the known
     prefix/suffix overlap instead of restarting from j=0) and
     retry at the same i. Only when j == 0 and still mismatched does
     i advance.

Complexity Analysis:
--------------------
Time:  solve (Rabin-Karp) - O(N+M) expected (O(1)-per-shift rolling
       hash scan + one O(M) hash of needle); worst case O(N*M) if
       hash collisions trigger many O(M) verification scans.
       solve_kmp (KMP) - O(N+M) always (O(M) to build lps, O(N) for
       the single scan - each mismatch's fallback work is amortized
       O(1) across the whole scan, no verification scans needed).
Space: solve - O(1) auxiliary (aside from O(M) to hash needle).
       solve_kmp - O(M) for the lps array.
"""


def solve(haystack, needle):
    if not haystack or len(haystack) < len(needle):
        return -1

    base = 31
    mod = 1_000_000_007
    n_hash = __hash__(needle, base, mod)
    p_hash = None

    for i in range(len(haystack) - len(needle) + 1):
        if p_hash is None:
            p_hash = __hash__(haystack[i : i + len(needle)], base, mod)
        else:
            p_hash = __inc_hash__(
                p_hash, base, haystack[i - 1], haystack[i + len(needle) - 1], len(needle), mod
            )

        if p_hash == n_hash and needle == haystack[i : i + len(needle)]:
            return i

    return -1


def __hash__(pattern, base, mod):
    hash_value = 0

    for char in pattern:
        hash_value = (hash_value * base + ord(char)) % mod

    return hash_value


def __inc_hash__(old_hash, base, og_char, ic_char, len_needle, mod):
    highest_power = pow(base, len_needle - 1, mod)
    new_hash = (old_hash - ord(og_char) * highest_power) % mod
    new_hash = (new_hash * base) % mod
    new_hash = (new_hash + ord(ic_char)) % mod

    return new_hash


def solve_kmp(haystack, needle):
    if not needle:
        return 0
    if len(haystack) < len(needle):
        return -1

    lps = __build_lps__(needle)
    i, j = 0, 0
    while i < len(haystack):
        if haystack[i] == needle[j]:
            i += 1
            j += 1
            if j == len(needle):
                return i - j
        else:
            if j > 0:
                j = lps[j - 1]
            else:
                i += 1

    return -1


def __build_lps__(pattern):
    lps = [0] * len(pattern)
    prev_lps, i = 0, 1

    while i < len(pattern):
        if pattern[i] == pattern[prev_lps]:
            prev_lps += 1
            lps[i] = prev_lps
            i += 1
        elif prev_lps == 0:
            lps[i] = 0
            i += 1
        else:
            prev_lps = lps[prev_lps - 1]

    return lps


if __name__ == "__main__":
    for search in (solve, solve_kmp):
        assert search("sadbutsad", "sad") == 0
        assert search("leftosee", "left") == 0
        assert search("hello", "ll") == 2
        assert search("aaaaa", "bba") == -1
        assert search("mississippi", "issip") == 4
        assert search("a", "a") == 0

    print("Example tests passed!")

    # ---- stress test vs independent brute force ----
    import random
    import string

    def brute_force(haystack, needle):
        return haystack.find(needle)

    random.seed(42)
    trials = 300
    for t in range(trials):
        haystack_len = random.randint(1, 50)
        needle_len = random.randint(1, haystack_len)
        alphabet = random.choice(["ab", "abc", string.ascii_lowercase])
        haystack = "".join(random.choice(alphabet) for _ in range(haystack_len))
        needle = "".join(random.choice(alphabet) for _ in range(needle_len))

        expected = brute_force(haystack, needle)
        actual_rk = solve(haystack, needle)
        actual_kmp = solve_kmp(haystack, needle)
        assert expected == actual_rk, (
            f"rabin-karp mismatch on trial {t}: haystack={haystack!r}, needle={needle!r}\n"
            f"expected={expected}, actual={actual_rk}"
        )
        assert expected == actual_kmp, (
            f"kmp mismatch on trial {t}: haystack={haystack!r}, needle={needle!r}\n"
            f"expected={expected}, actual={actual_kmp}"
        )

    print(f"Stress test passed: {trials} trials.")

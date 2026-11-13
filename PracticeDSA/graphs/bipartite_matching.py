"""
Maximum Bipartite Matching (classic formulation).

Given `m` applicants and `n` jobs, and a boolean adjacency matrix
`qualified[i][j] = True` iff applicant i is qualified for job j,
find the maximum number of applicants that can be simultaneously
assigned to jobs such that:
  - each applicant is assigned to at most one job they're qualified for
  - each job is assigned to at most one applicant

Return the maximum matching size.

Algorithm: Kuhn's algorithm (DFS-based augmenting path search).
For each applicant (in order), try to find it a job via try_assign:
  - walk its qualified jobs
  - if a job is free, take it
  - if a job is taken, try to recursively relocate the current holder
    to one of ITS other qualified jobs (the augmenting path step)
  - `visited` tracks jobs already explored in THIS attempt, to avoid
    infinite recursion / revisiting the same job twice in one search

Complexity: O(m*n) time -- for each of the m applicants, try_assign visits
each of the n jobs at most once per call (guarded by `visited`), doing O(1)
work per visit. O(n) extra space for `visited`/`match_job`, O(m) worst-case
recursion depth (a chain of relocations through every applicant).
"""

from typing import List


def max_bipartite_matching(qualified: List[List[bool]]) -> int:
    m = len(qualified)  # number of applicants
    n = len(qualified[0]) if m else 0  # number of jobs

    match_job = {}  # job index -> applicant index currently assigned

    def try_assign(applicant: int, visited: set) -> bool:
        for i in range(n):
            if qualified[applicant][i] and i not in visited:
                visited.add(i)
                if i not in match_job or try_assign(match_job[i], visited):
                    match_job[i] = applicant
                    return True

        return False

    max_matching = 0
    for applicant in range(m):
        visited = set()
        if try_assign(applicant, visited):
            max_matching += 1

    return max_matching


if __name__ == "__main__":
    # Example from our trace: A->{1,2}, B->{1}, C->{2,3} (0-indexed jobs: 0,1,2)
    # A=0, B=1, C=2 ; job1=0, job2=1, job3=2
    qualified = [
        [True, True, False],  # A qualified for job1, job2
        [True, False, False],  # B qualified for job1 only
        [False, True, True],  # C qualified for job2, job3
    ]
    result = max_bipartite_matching(qualified)
    print(f"Max matching: {result}")
    assert result == 3, f"expected 3, got {result}"

    # Greedy-trap case: order matters without the relocation step, but
    # the algorithm should still find max=2 regardless of order.
    # A->{1}, B->{1,2}, C->{2} with only 2 jobs (indices 0,1)
    qualified_2 = [
        [True, False],  # A->job1 only
        [True, True],  # B->job1 or job2
        [False, True],  # C->job2 only
    ]
    result_2 = max_bipartite_matching(qualified_2)
    print(f"Max matching (2 jobs, 3 applicants): {result_2}")
    assert result_2 == 2, f"expected 2, got {result_2}"

    # No possible matching at all (disjoint/unqualified)
    qualified_3 = [
        [False, False],
        [False, False],
    ]
    result_3 = max_bipartite_matching(qualified_3)
    print(f"Max matching (no edges): {result_3}")
    assert result_3 == 0, f"expected 0, got {result_3}"

    # Perfect matching, fully connected (every applicant qualifies for every job)
    qualified_4 = [[True, True, True] for _ in range(3)]
    result_4 = max_bipartite_matching(qualified_4)
    print(f"Max matching (fully connected 3x3): {result_4}")
    assert result_4 == 3, f"expected 3, got {result_4}"

    # Random stress test against a brute-force oracle (tries every
    # applicant -> job-or-none assignment, not just a fixed-order subset)
    import random
    import itertools

    def brute_force(quals):
        mm = len(quals)
        nn = len(quals[0]) if mm else 0
        best = 0
        for assignment in itertools.product(list(range(nn)) + [-1], repeat=mm):
            used, cnt, valid = set(), 0, True
            for applicant, job in enumerate(assignment):
                if job == -1:
                    continue
                if job in used or not quals[applicant][job]:
                    valid = False
                    break
                used.add(job)
                cnt += 1
            if valid:
                best = max(best, cnt)
        return best

    random.seed(42)
    for _ in range(300):
        rm, rn = random.randint(1, 5), random.randint(1, 5)
        rq = [[random.random() < 0.5 for _ in range(rn)] for _ in range(rm)]
        assert max_bipartite_matching(rq) == brute_force(rq)

    print("All tests passed.")

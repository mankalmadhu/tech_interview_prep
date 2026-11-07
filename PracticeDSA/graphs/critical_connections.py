# https://leetcode.com/problems/critical-connections-in-a-network/
"""
Critical Connections in a Network

There are n servers numbered from 0 to n - 1 connected by
undirected server-to-server connections forming a network where
connections[i] = [ai, bi] represents a connection between servers ai
and bi. Any server can reach other servers directly or indirectly
through the network.

A critical connection is a connection that, if removed, will make
some servers unable to reach some other server (i.e. it's a BRIDGE
- an edge that is not part of any cycle).

Return all critical connections in the network, in any order.

Example:
Input: n = 4, connections = [[0,1],[1,2],[2,0],[1,3]]
Output: [[1,3]]
Explanation: 0-1-2 form a triangle (cycle), so none of those 3 edges
are critical. 1-3 is a pendant edge (not in any cycle) -> bridge.

Approach: Tarjan's bridge-finding algorithm, single DFS pass.
---------------------------------------------------------------
Core intuition: an edge is a bridge IFF it is not part of any cycle
(if it's in a cycle, the rest of the cycle is always an alternate
path around it). DFS naturally splits every edge of an undirected
graph into one of two kinds:
  - tree edge:  first time visiting a brand-new node.
  - back edge:  an edge to an already-visited ANCESTOR (undirected
    DFS never produces "cross" edges to unrelated nodes - only tree
    edges and back edges).
A tree edge (u,v) is part of a cycle exactly when v's subtree has
some back edge reaching back up to u or higher - that back edge
closes the loop around (u,v).

To detect this, track two numbers per node during DFS:
  - disc[node]: visit-order timestamp (0, 1, 2, ... in discovery
    order). Smaller disc = higher up / earlier ancestor.
  - low[node]: the smallest disc reachable from node's own subtree,
    using tree edges downward plus AT MOST ONE back edge upward.
    Think of it as "how high can a rope from anywhere in this
    subtree reach, using one shortcut back edge?"

Tree edge (u,v) is a bridge IFF low[v] > disc[u] - i.e. v's subtree's
longest rope still can't reach back up to u (or past u), so cutting
(u,v) truly strands v's subtree.

Worked trace (Example above), DFS from node 0, adjacency order
0:[1,2], 1:[0,2,3], 2:[1,0], 3:[1]:
  visit 0: disc[0]=0, low[0]=0
  visit 1 (tree edge 0->1): disc[1]=1, low[1]=1
  visit 2 (tree edge 1->2): disc[2]=2, low[2]=2
    neighbor 0 already visited, not parent(1) -> back edge 2->0
    low[2] = min(low[2], disc[0]) = min(2, 0) = 0
  backtrack to 1: low[1] = min(low[1], low[2]) = min(1, 0) = 0
    is low[2]=0 > disc[1]=1? No -> (1,2) not a bridge (in the cycle)
  visit 3 (tree edge 1->3): disc[3]=3, low[3]=3 (no other neighbors)
  backtrack to 1: is low[3]=3 > disc[1]=1? Yes -> (1,3) IS A BRIDGE
  backtrack to 0: low[0] = min(low[0], low[1]) = 0
    is low[1]=0 > disc[0]=0? No -> (0,1) not a bridge (in the cycle)
  Result: [[1,3]] - matches expected output.

Note: this is a named classical algorithm (like Fenwick Tree,
Segment Tree, KMP) - the goal here is recognition + recall via
spaced repetition, not re-deriving it from first principles each
time.

Complexity Analysis:
---------------------
Time:  O(V+E) - every node visited once, every edge examined a
       constant number of times.
Space: O(V+E) - adjacency list is O(E); disc, low, recursion stack
       are O(V); bridges list up to O(E).
"""

from collections import defaultdict


class Solution:
    def criticalConnections(self, n, connections):
        adj = defaultdict(list)
        for u, v in connections:
            adj[u].append(v)
            adj[v].append(u)

        disc = {}
        low = {}
        bridges = []

        self._dfs(0, -1, disc, low, adj, bridges)

        return bridges

    def _dfs(self, node, parent, disc, low, adj, bridges):
        disc[node] = low[node] = len(disc)

        for neighbor in adj[node]:
            if neighbor == parent:
                continue

            if neighbor not in disc:
                self._dfs(neighbor, node, disc, low, adj, bridges)
                low[node] = min(low[node], low[neighbor])
                if low[neighbor] > disc[node]:
                    bridges.append([node, neighbor])
            else:
                low[node] = min(low[node], disc[neighbor])


def normalize(edges):
    """Helper: sort each edge pair and sort the list of edges, so
    order-independent comparison is easy."""
    return sorted(sorted(e) for e in edges)


if __name__ == "__main__":
    sol = Solution()

    assert normalize(sol.criticalConnections(4, [[0, 1], [1, 2], [2, 0], [1, 3]])) == [
        [1, 3]
    ]
    assert normalize(sol.criticalConnections(2, [[0, 1]])) == [[0, 1]]
    assert normalize(
        sol.criticalConnections(
            6, [[0, 1], [1, 2], [2, 0], [3, 4], [4, 5], [5, 3], [2, 3]]
        )
    ) == [[2, 3]]
    assert sol.criticalConnections(1, []) == []
    assert normalize(sol.criticalConnections(4, [[0, 1], [1, 2], [2, 3]])) == [
        [0, 1],
        [1, 2],
        [2, 3],
    ]
    # same graph as example 1, with edge directions reversed
    assert normalize(
        sol.criticalConnections(4, [[1, 0], [2, 1], [0, 2], [3, 1]])
    ) == [[1, 3]]

    print("Example tests passed!")

    # ---- stress test vs independent BFS-connectivity oracle ----
    import random
    from collections import deque

    def brute_force(n, connections):
        """Independent approach: for each edge, remove it and check
        connectivity via BFS; if the graph becomes disconnected,
        it's a bridge."""

        def is_connected(adj, n, skip_edge):
            if n == 0:
                return True
            visited = {0}
            queue = deque([0])
            while queue:
                node = queue.popleft()
                for nb in adj[node]:
                    if (node, nb) == skip_edge or (nb, node) == skip_edge:
                        continue
                    if nb not in visited:
                        visited.add(nb)
                        queue.append(nb)
            return len(visited) == n

        adj = defaultdict(list)
        for u, v in connections:
            adj[u].append(v)
            adj[v].append(u)

        return [
            [u, v] for u, v in connections if not is_connected(adj, n, (u, v))
        ]

    def random_connected_graph(max_nodes):
        n = random.randint(1, max_nodes)
        nodes = list(range(n))
        random.shuffle(nodes)
        edges = set()
        for i in range(1, n):
            parent = nodes[random.randint(0, i - 1)]
            child = nodes[i]
            edges.add((min(parent, child), max(parent, child)))
        extra = random.randint(0, n)
        for _ in range(extra):
            a, b = random.randint(0, n - 1), random.randint(0, n - 1)
            if a != b:
                edges.add((min(a, b), max(a, b)))
        edge_list = [list(e) for e in edges]
        random.shuffle(edge_list)
        edge_list = [
            [v, u] if random.random() < 0.5 else [u, v] for u, v in edge_list
        ]
        return n, edge_list

    random.seed(2024)
    trials = 300
    for t in range(trials):
        n, connections = random_connected_graph(10)
        expected = normalize(brute_force(n, connections))
        actual = normalize(sol.criticalConnections(n, connections))
        assert expected == actual, (
            f"trial {t}: n={n} connections={connections} "
            f"expected={expected} actual={actual}"
        )

    print(f"Stress test passed: {trials} trials.")

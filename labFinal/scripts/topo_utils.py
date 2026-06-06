from pathlib import Path

def read_topology(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    n, _ = map(int, lines[0].split())
    adj = [[False] * n for _ in range(n)]
    for i in range(n):
        adj[i][i] = True
    for line in lines[1:]:
        u, v = map(int, line.split())
        adj[u][v] = True
        adj[v][u] = True
    closed = [{j for j in range(n) if adj[i][j]} for i in range(n)]
    return adj, closed


def read_case(path):
    with open(path, "r", encoding="utf-8") as f:
        num_nodes = int(f.readline())
        num_nets = int(f.readline())
        nets = [[int(x) for x in f.readline().split()] for _ in range(num_nets)]
        fixed = {}
        part = 0
        for line in f:
            for item in line.split():
                fixed[int(item)] = part
            part += 1
    return num_nodes, nets, fixed


def evaluate(nets, assignment, adj):
    cut = 0
    bad = 0
    for net in nets:
        parts = [assignment[v] for v in net]
        if len(set(parts)) > 1:
            cut += 1
        ok = True
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                if not adj[parts[i]][parts[j]]:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            bad += 1
    return cut, bad


def build_neighbors(num_nodes, nets):
    neighbors = [set() for _ in range(num_nodes)]
    for net in nets:
        if len(net) != 2:
            continue
        a, b = net
        neighbors[a].add(b)
        neighbors[b].add(a)
    return neighbors


def choose_hub(num_parts, nets, fixed, adj):
    best = None
    for hub in range(num_parts):
        bad = 0
        cut = 0
        for net in nets:
            parts = [fixed.get(v, hub) for v in net]
            if len(set(parts)) > 1:
                cut += 1
            ok = True
            for i in range(len(parts)):
                for j in range(i + 1, len(parts)):
                    if not adj[parts[i]][parts[j]]:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                bad += 1
        score = (bad, cut, hub)
        if best is None or score < best:
            best = score
    return best[2]


def constructive_assignment(num_nodes, nets, fixed, adj, closed):
    num_parts = len(adj)
    hub = choose_hub(num_parts, nets, fixed, adj)
    assignment = [hub] * num_nodes
    for v, p in fixed.items():
        assignment[v] = p

    neighbors = build_neighbors(num_nodes, nets)
    for v in range(num_nodes):
        if v in fixed:
            continue
        allowed = set(range(num_parts))
        has_fixed_neighbor = False
        for u in neighbors[v]:
            if u in fixed:
                allowed &= closed[fixed[u]]
                has_fixed_neighbor = True
        if has_fixed_neighbor and allowed:
            assignment[v] = min(allowed, key=lambda p: (p != hub, p))

    return assignment, hub


def allowed_sets_from_fixed(num_nodes, neighbors, fixed, closed, num_parts):
    allowed_sets = []
    full = set(range(num_parts))
    for v in range(num_nodes):
        if v in fixed:
            allowed_sets.append({fixed[v]})
            continue
        allowed = set(full)
        for u in neighbors[v]:
            if u in fixed:
                allowed &= closed[fixed[u]]
        if not allowed:
            allowed = set(full)
        allowed_sets.append(allowed)
    return allowed_sets


def min_conflicts_balance(assignment, nets, fixed, adj, rounds=12):
    num_nodes = len(assignment)
    num_parts = len(adj)
    target = (num_nodes + num_parts - 1) // num_parts
    neighbors = build_neighbors(num_nodes, nets)
    closed = [{j for j in range(num_parts) if adj[i][j]} for i in range(num_parts)]
    allowed_sets = allowed_sets_from_fixed(num_nodes, neighbors, fixed, closed, num_parts)

    sizes = [0] * num_parts
    for p in assignment:
        sizes[p] += 1

    for _ in range(rounds):
        conflict_nodes = []
        for v in range(num_nodes):
            if v in fixed:
                continue
            pv = assignment[v]
            bad = any(not adj[pv][assignment[u]] for u in neighbors[v])
            if bad or sizes[pv] > target * 1.5:
                conflict_nodes.append(v)

        conflict_nodes.sort(key=lambda v: (-len(neighbors[v]), sizes[assignment[v]]))
        changed = False
        for v in conflict_nodes[: min(len(conflict_nodes), 200000)]:
            old_p = assignment[v]
            best_p = old_p
            best_key = None
            for p in allowed_sets[v]:
                if p == old_p:
                    continue
                bad = 0
                cut = 0
                for u in neighbors[v]:
                    if not adj[p][assignment[u]]:
                        bad += 1
                    if p != assignment[u]:
                        cut += 1
                new_src = sizes[old_p] - 1
                new_dst = sizes[p] + 1
                balance = abs(new_src - target) + abs(new_dst - target)
                key = (bad, balance, cut, sizes[p])
                if best_key is None or key < best_key:
                    best_key = key
                    best_p = p

            if best_p != old_p:
                current_bad = sum(1 for u in neighbors[v] if not adj[old_p][assignment[u]])
                current_balance = abs(sizes[old_p] - target)
                if best_key and (best_key[0] < current_bad or best_key[1] < current_balance):
                    assignment[v] = best_p
                    sizes[old_p] -= 1
                    sizes[best_p] += 1
                    changed = True

        if not changed:
            break
    return sizes


def local_bad_and_cut(v, new_part, neighbors, assignment, adj):
    bad = 0
    cut = 0
    for u in neighbors[v]:
        pu = assignment[u]
        if new_part != pu:
            cut += 1
        if not adj[new_part][pu]:
            bad += 1
    return bad, cut


def balance_without_more_violations(assignment, nets, fixed, adj, max_rounds=20):
    num_nodes = len(assignment)
    num_parts = len(adj)
    target = (num_nodes + num_parts - 1) // num_parts
    cap = int(target * 1.50) + 1
    neighbors = build_neighbors(num_nodes, nets)

    sizes = [0] * num_parts
    for p in assignment:
        sizes[p] += 1

    for _ in range(max_rounds):
        moved = False
        over_parts = sorted(range(num_parts), key=lambda p: sizes[p], reverse=True)
        under_parts = sorted(range(num_parts), key=lambda p: sizes[p])
        for src in over_parts:
            if sizes[src] <= cap:
                continue
            candidates = [v for v, p in enumerate(assignment) if p == src and v not in fixed]
            candidates.sort(key=lambda v: len(neighbors[v]))
            for v in candidates[:50000]:
                old_bad, _ = local_bad_and_cut(v, assignment[v], neighbors, assignment, adj)
                best_part = None
                best_key = None
                for dst in under_parts:
                    if dst == src or sizes[dst] >= cap:
                        continue
                    new_bad, new_cut = local_bad_and_cut(v, dst, neighbors, assignment, adj)
                    if new_bad > old_bad:
                        continue
                    key = (new_bad, new_cut, sizes[dst])
                    if best_key is None or key < best_key:
                        best_key = key
                        best_part = dst
                if best_part is not None:
                    assignment[v] = best_part
                    sizes[src] -= 1
                    sizes[best_part] += 1
                    moved = True
                    if sizes[src] <= cap:
                        break
        if not moved:
            break
    return sizes


def batch_expand_from_hub(assignment, nets, fixed, adj, max_rounds=30):
    num_nodes = len(assignment)
    num_parts = len(adj)
    target = (num_nodes + num_parts - 1) // num_parts
    cap = int(target * 1.20) + 1
    neighbors = build_neighbors(num_nodes, nets)

    sizes = [0] * num_parts
    for p in assignment:
        sizes[p] += 1

    for _ in range(max_rounds):
        moved_any = False
        src = max(range(num_parts), key=lambda p: sizes[p])
        if sizes[src] <= cap:
            break

        dsts = [p for p in range(num_parts) if p != src and adj[src][p] and sizes[p] < cap]
        dsts.sort(key=lambda p: sizes[p])
        if not dsts:
            break

        for dst in dsts:
            if sizes[src] <= cap:
                break
            quota = min(cap - sizes[dst], sizes[src] - cap)
            if quota <= 0:
                continue

            candidates = []
            for v, p in enumerate(assignment):
                if p != src or v in fixed:
                    continue
                bad_after = 0
                cut_after = 0
                dst_neighbors = 0
                for u in neighbors[v]:
                    pu = assignment[u]
                    if pu == dst:
                        dst_neighbors += 1
                    if not adj[dst][pu]:
                        bad_after += 1
                    if dst != pu:
                        cut_after += 1
                # Prefer nodes already connected to dst and unlikely to create violations.
                key = (bad_after, cut_after - dst_neighbors * 2, len(neighbors[v]))
                candidates.append((key, v))

            candidates.sort()
            moved = 0
            for _, v in candidates:
                if moved >= quota:
                    break
                bad_old = sum(1 for u in neighbors[v] if not adj[src][assignment[u]])
                bad_new = sum(1 for u in neighbors[v] if not adj[dst][assignment[u]])
                if bad_new > bad_old + 1:
                    continue
                assignment[v] = dst
                sizes[src] -= 1
                sizes[dst] += 1
                moved += 1
                moved_any = True

        if not moved_any:
            break
    return sizes

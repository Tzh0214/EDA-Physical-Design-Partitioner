from topo_repair import count_sizes


SPREAD_FACTOR = 1.7


def legal_to(vertex, dst, assignment, neighbors, adj):
    for other in neighbors[vertex]:
        if not adj[dst][assignment[other]]:
            return False
    return True


def strict_legal_spread(assignment, fixed, neighbors, adj, factor=SPREAD_FACTOR, max_rounds=8):
    num_parts = len(adj)
    target = (len(assignment) + num_parts - 1) // num_parts
    cap = int(target * factor) + 1
    sizes = count_sizes(assignment, num_parts)
    moved_total = 0

    for _ in range(max_rounds):
        moved = 0
        over_parts = sorted([p for p in range(num_parts) if sizes[p] > cap], key=lambda p: sizes[p], reverse=True)
        under_parts = sorted([p for p in range(num_parts) if sizes[p] < cap], key=lambda p: sizes[p])

        for src in over_parts:
            candidates = [v for v, part in enumerate(assignment) if part == src and v not in fixed]
            candidates.sort(key=lambda v: (len(neighbors[v]), v))

            for vertex in candidates:
                if sizes[src] <= cap:
                    break
                if assignment[vertex] != src:
                    continue

                best = None
                for dst in under_parts:
                    if dst == src or sizes[dst] >= cap:
                        continue
                    if not legal_to(vertex, dst, assignment, neighbors, adj):
                        continue
                    cut_after = sum(1 for other in neighbors[vertex] if assignment[other] != dst)
                    key = (cut_after, sizes[dst], dst)
                    if best is None or key < best[0]:
                        best = (key, dst)

                if best is None:
                    continue
                dst = best[1]
                assignment[vertex] = dst
                sizes[src] -= 1
                sizes[dst] += 1
                moved += 1

        moved_total += moved
        if moved == 0:
            break

    return sizes, moved_total, cap


def legal_cut_refinement(assignment, fixed, neighbors, adj, sizes, max_rounds=10):
    max_limit = max(sizes)
    moved_total = 0

    for _ in range(max_rounds):
        moved = 0
        for vertex in range(len(assignment)):
            if vertex in fixed:
                continue
            src = assignment[vertex]
            old_cut = sum(1 for other in neighbors[vertex] if assignment[other] != src)
            best_cut = old_cut
            best_part = src

            for dst in range(len(adj)):
                if dst == src or sizes[dst] + 1 > max_limit:
                    continue
                if not legal_to(vertex, dst, assignment, neighbors, adj):
                    continue
                new_cut = sum(1 for other in neighbors[vertex] if assignment[other] != dst)
                if new_cut < best_cut:
                    best_cut = new_cut
                    best_part = dst

            if best_part != src:
                assignment[vertex] = best_part
                sizes[src] -= 1
                sizes[best_part] += 1
                moved += 1

        moved_total += moved
        if moved == 0:
            break

    return sizes, moved_total

import time

from topo_utils import (
    read_case,
    read_topology,
    build_neighbors,
    evaluate,
    constructive_assignment,
    min_conflicts_balance,
    batch_expand_from_hub,
    balance_without_more_violations,
)


UNOPTIMIZED_CUT = {
    "case1": 731658,
    "case2": 975976,
    "case3": 1219663,
    "case4": 1463690,
    "case5": 1707461,
    "case6": 1951450,
    "case7": 2195636,
    "case8": 2439628,
}

PREVIOUS_CUT = {
    "case1": 487749,
    "case2": 650581,
    "case3": 814612,
    "case4": 976527,
    "case5": 1138085,
    "case6": 1301716,
    "case7": 1463776,
    "case8": 1626721,
}


def count_sizes(assignment, num_parts):
    sizes = [0] * num_parts
    for part in assignment:
        sizes[part] += 1
    return sizes


def fixed_violations(assignment, fixed):
    return sum(1 for vertex, part in fixed.items() if assignment[vertex] != part)


def bad_edges(nets, assignment, adj):
    return [
        (net[0], net[1])
        for net in nets
        if len(net) == 2 and not adj[assignment[net[0]]][assignment[net[1]]]
    ]


def connected_components(block, neighbors):
    left = set(block)
    components = []
    while left:
        start = left.pop()
        comp = {start}
        stack = [start]
        while stack:
            vertex = stack.pop()
            for other in neighbors[vertex]:
                if other in left:
                    left.remove(other)
                    comp.add(other)
                    stack.append(other)
        components.append(comp)
    return components


def solve_component(comp, assignment, neighbors, fixed, adj, closed, sizes, time_limit=5.0, max_nodes=80):
    if len(comp) > max_nodes:
        return None

    num_parts = len(adj)
    target = (len(assignment) + num_parts - 1) // num_parts
    comp = set(comp)
    comp_edges = []
    var_neighbors = {vertex: set() for vertex in comp}

    for vertex in comp:
        for other in neighbors[vertex]:
            if other in comp and vertex < other:
                comp_edges.append((vertex, other))
                var_neighbors[vertex].add(other)
                var_neighbors[other].add(vertex)

    domains = {}
    for vertex in comp:
        if vertex in fixed:
            domains[vertex] = {fixed[vertex]}
            continue
        domain = set(range(num_parts))
        for other in neighbors[vertex]:
            if other not in comp:
                domain &= closed[assignment[other]]
        if not domain:
            return None
        domains[vertex] = domain

    changed = True
    while changed:
        changed = False
        for a, b in comp_edges:
            for left, right in ((a, b), (b, a)):
                keep = {p for p in domains[left] if any(adj[p][q] for q in domains[right])}
                if not keep:
                    return None
                if len(keep) != len(domains[left]):
                    domains[left] = keep
                    changed = True

    chosen = {}
    start_time = time.perf_counter()

    def value_key(vertex, part):
        cut = 0
        for other in neighbors[vertex]:
            other_part = chosen.get(other, assignment[other])
            if part != other_part:
                cut += 1
        return cut, abs(sizes[part] + 1 - target), part

    def search():
        if time.perf_counter() - start_time > time_limit:
            return None
        if len(chosen) == len(comp):
            return dict(chosen)

        best_vertex = None
        best_values = None
        best_key = None
        for vertex in comp:
            if vertex in chosen:
                continue
            values = []
            for part in domains[vertex]:
                ok = True
                for other in var_neighbors[vertex]:
                    if other in chosen and not adj[part][chosen[other]]:
                        ok = False
                        break
                if ok:
                    values.append(part)
            if not values:
                return None
            key = (len(values), -len(var_neighbors[vertex]), len(domains[vertex]))
            if best_key is None or key < best_key:
                best_key = key
                best_vertex = vertex
                best_values = values

        best_values.sort(key=lambda part: value_key(best_vertex, part))
        for part in best_values:
            chosen[best_vertex] = part
            result = search()
            if result is not None:
                return result
            del chosen[best_vertex]
        return None

    return search()


def local_csp_repair(assignment, nets, fixed, adj, closed, neighbors, sizes):
    repaired = 0
    for radius in range(4):
        current_bad = bad_edges(nets, assignment, adj)
        if not current_bad:
            break

        base = {vertex for edge in current_bad for vertex in edge}
        block = set(base)
        frontier = set(base)
        for _ in range(radius):
            next_frontier = set()
            for vertex in frontier:
                next_frontier.update(neighbors[vertex])
            next_frontier = {vertex for vertex in next_frontier if vertex not in fixed}
            block |= next_frontier
            frontier = next_frontier

        for comp in sorted(connected_components(block, neighbors), key=len):
            if not any(a in comp or b in comp for a, b in current_bad):
                continue
            solution = solve_component(comp, assignment, neighbors, fixed, adj, closed, sizes)
            if solution is None:
                continue
            for vertex, part in solution.items():
                old_part = assignment[vertex]
                assignment[vertex] = part
                sizes[old_part] -= 1
                sizes[part] += 1
            repaired += 1

    return repaired


def strict_topo_assignment(num_nodes, nets, fixed, adj, closed):
    assignment, hub = constructive_assignment(num_nodes, nets, fixed, adj, closed)
    sizes = min_conflicts_balance(assignment, nets, fixed, adj)
    sizes = batch_expand_from_hub(assignment, nets, fixed, adj)
    sizes = balance_without_more_violations(assignment, nets, fixed, adj)
    sizes = count_sizes(assignment, len(adj))

    neighbors = build_neighbors(num_nodes, nets)
    repaired = local_csp_repair(assignment, nets, fixed, adj, closed, neighbors, sizes)
    if not bad_edges(nets, assignment, adj):
        sizes = balance_without_more_violations(assignment, nets, fixed, adj, max_rounds=10)

    return assignment, sizes, hub, repaired

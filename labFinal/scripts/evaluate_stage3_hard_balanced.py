from collections import deque
import random

from common import ROOT, fmt, generated_cases, load_optimal_mfs2, opt_completion, pct_gap_to_opt, pct_improve, write_report
from topo_utils import (
    read_case,
    read_topology,
    build_neighbors,
    evaluate,
    min_conflicts_balance,
    balance_without_more_violations,
)
from topo_repair import solve_component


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

SOFT_TOPO_CUT = {
    "case1": 613722,
    "case2": 817862,
    "case3": 1023265,
    "case4": 1226939,
    "case5": 1431851,
    "case6": 1638109,
    "case7": 1842134,
    "case8": 2046316,
}

SOFT_TOPO_BAD = {
    "case1": 15841,
    "case2": 21405,
    "case3": 26816,
    "case4": 31822,
    "case5": 37654,
    "case6": 42676,
    "case7": 48240,
    "case8": 53795,
}


def fixed_bfs_initial_assignment(num_nodes, fixed, neighbors):
    assignment = [-1] * num_nodes
    queue = deque()
    for vertex, part in fixed.items():
        assignment[vertex] = part
        queue.append(vertex)

    while queue:
        vertex = queue.popleft()
        part = assignment[vertex]
        for next_vertex in neighbors[vertex]:
            if assignment[next_vertex] < 0:
                assignment[next_vertex] = part
                queue.append(next_vertex)

    for vertex, part in enumerate(assignment):
        if part < 0:
            assignment[vertex] = 0
    return assignment


def count_sizes(assignment, num_parts):
    sizes = [0] * num_parts
    for part in assignment:
        sizes[part] += 1
    return sizes


def local_bad_cut(vertex, part, neighbors, assignment, adj, override=None):
    bad = 0
    cut = 0
    for other in neighbors[vertex]:
        other_part = override.get(other, assignment[other]) if override else assignment[other]
        if not adj[part][other_part]:
            bad += 1
        if part != other_part:
            cut += 1
    return bad, cut


def conflict_vertices(nets, assignment, adj, fixed):
    vertices = set()
    bad_edges = []
    for net in nets:
        if len(net) != 2:
            continue
        a, b = net
        if not adj[assignment[a]][assignment[b]]:
            bad_edges.append((a, b))
            if a not in fixed:
                vertices.add(a)
            if b not in fixed:
                vertices.add(b)
    return vertices, bad_edges


def single_vertex_repair(assignment, nets, fixed, adj, neighbors, sizes, round_id):
    num_parts = len(adj)
    target = (len(assignment) + num_parts - 1) // num_parts
    vertices, _ = conflict_vertices(nets, assignment, adj, fixed)
    order = list(vertices)
    if round_id % 2:
        random.Random(2026 + round_id).shuffle(order)
    else:
        order.sort(
            key=lambda vertex: (
                -local_bad_cut(vertex, assignment[vertex], neighbors, assignment, adj)[0],
                -len(neighbors[vertex]),
            )
        )

    moved = 0
    for vertex in order:
        old_part = assignment[vertex]
        old_bad, old_cut = local_bad_cut(vertex, old_part, neighbors, assignment, adj)
        best_key = (old_bad, old_cut, max(0, sizes[old_part] - target * 2), old_part)
        best_part = old_part

        for part in range(num_parts):
            if part == old_part:
                continue
            new_bad, new_cut = local_bad_cut(vertex, part, neighbors, assignment, adj)
            overflow = max(0, sizes[part] + 1 - int(target * 2.2))
            balance_hint = abs(sizes[part] + 1 - target) // 1000
            key = (new_bad, new_cut, overflow, balance_hint, part)
            if key < best_key:
                best_key = key
                best_part = part

        if best_part != old_part and best_key[0] <= old_bad:
            assignment[vertex] = best_part
            sizes[old_part] -= 1
            sizes[best_part] += 1
            moved += 1
    return moved


def best_local_parts(vertex, neighbors, assignment, adj, sizes, target, limit=8):
    scored = []
    for part in range(len(adj)):
        bad, cut = local_bad_cut(vertex, part, neighbors, assignment, adj)
        balance_hint = abs(sizes[part] - target) // 1000
        scored.append((bad, cut, balance_hint, part))
    scored.sort()
    return [part for _, _, _, part in scored[:limit]]


def pair_edge_repair(assignment, nets, fixed, adj, neighbors, sizes, round_id):
    num_parts = len(adj)
    target = (len(assignment) + num_parts - 1) // num_parts
    _, bad_edges = conflict_vertices(nets, assignment, adj, fixed)
    random.Random(4096 + round_id).shuffle(bad_edges)

    moved = 0
    for a, b in bad_edges[:30000]:
        if a in fixed and b in fixed:
            continue
        old_a = assignment[a]
        old_b = assignment[b]
        if adj[old_a][old_b]:
            continue

        parts_a = [old_a] if a in fixed else best_local_parts(a, neighbors, assignment, adj, sizes, target)
        parts_b = [old_b] if b in fixed else best_local_parts(b, neighbors, assignment, adj, sizes, target)
        current_override = {a: old_a, b: old_b}
        current_bad = (
            local_bad_cut(a, old_a, neighbors, assignment, adj, current_override)[0]
            + local_bad_cut(b, old_b, neighbors, assignment, adj, current_override)[0]
        )
        current_cut = (
            local_bad_cut(a, old_a, neighbors, assignment, adj, current_override)[1]
            + local_bad_cut(b, old_b, neighbors, assignment, adj, current_override)[1]
        )
        best_key = (current_bad, current_cut, 0)
        best_pair = (old_a, old_b)

        for part_a in parts_a:
            for part_b in parts_b:
                if part_a == old_a and part_b == old_b:
                    continue
                if not adj[part_a][part_b]:
                    continue
                override = {a: part_a, b: part_b}
                new_bad = (
                    local_bad_cut(a, part_a, neighbors, assignment, adj, override)[0]
                    + local_bad_cut(b, part_b, neighbors, assignment, adj, override)[0]
                )
                new_cut = (
                    local_bad_cut(a, part_a, neighbors, assignment, adj, override)[1]
                    + local_bad_cut(b, part_b, neighbors, assignment, adj, override)[1]
                )
                overflow = max(0, sizes[part_a] + 1 - int(target * 2.2)) + max(
                    0, sizes[part_b] + 1 - int(target * 2.2)
                )
                key = (new_bad, new_cut, overflow)
                if key < best_key:
                    best_key = key
                    best_pair = (part_a, part_b)

        if best_pair != (old_a, old_b) and best_key[0] <= current_bad:
            part_a, part_b = best_pair
            assignment[a] = part_a
            assignment[b] = part_b
            sizes[old_a] -= 1
            sizes[part_a] += 1
            sizes[old_b] -= 1
            sizes[part_b] += 1
            moved += 1
    return moved


def conflict_subgraph_recolor(assignment, nets, fixed, adj, neighbors, sizes, rounds=25):
    num_parts = len(adj)
    target = (len(assignment) + num_parts - 1) // num_parts

    for round_id in range(rounds):
        vertices, _ = conflict_vertices(nets, assignment, adj, fixed)
        if not vertices:
            break

        block = set(vertices)
        for vertex in list(vertices):
            for other in neighbors[vertex]:
                if other in fixed:
                    continue
                if (other * 1315423911 + vertex * 2654435761 + round_id) % 7 == 0:
                    block.add(other)

        order = list(block)
        random.Random(9000 + round_id).shuffle(order)
        moved = 0

        for vertex in order:
            if vertex in fixed:
                continue
            old_part = assignment[vertex]
            old_bad, old_cut = local_bad_cut(vertex, old_part, neighbors, assignment, adj)
            best_key = (old_bad, old_cut, max(0, sizes[old_part] - target), old_part)
            best_part = old_part

            parts = list(range(num_parts))
            random.Random(round_id + vertex).shuffle(parts)
            for part in parts:
                if part == old_part:
                    continue
                new_bad, new_cut = local_bad_cut(vertex, part, neighbors, assignment, adj)
                overflow = max(0, sizes[part] + 1 - int(target * 1.8))
                balance_hint = abs(sizes[part] + 1 - target) // 500
                key = (new_bad, new_cut, overflow, balance_hint, part)
                if key < best_key:
                    best_key = key
                    best_part = part

            if best_part != old_part and best_key[0] <= old_bad:
                assignment[vertex] = best_part
                sizes[old_part] -= 1
                sizes[best_part] += 1
                moved += 1

        if moved == 0:
            break

    return sizes


def edge_block(edge, neighbors, fixed, radius):
    block = set(edge)
    frontier = set(edge)
    for _ in range(radius):
        next_frontier = set()
        for vertex in frontier:
            next_frontier.update(neighbors[vertex])
        next_frontier = {vertex for vertex in next_frontier if vertex not in fixed}
        block |= next_frontier
        frontier = next_frontier
    return block


def edge_csp_repair(assignment, nets, fixed, adj, neighbors, sizes, max_passes=5, max_edges_per_pass=None):
    closed = [{j for j in range(len(adj)) if adj[i][j]} for i in range(len(adj))]

    for _ in range(max_passes):
        _, bad_edges = conflict_vertices(nets, assignment, adj, fixed)
        if not bad_edges:
            break
        bad_edges.sort(key=lambda edge: (len(neighbors[edge[0]]) + len(neighbors[edge[1]]), edge[0], edge[1]))
        solved = 0

        if max_edges_per_pass is not None:
            bad_edges = bad_edges[:max_edges_per_pass]

        for edge in bad_edges:
            if adj[assignment[edge[0]]][assignment[edge[1]]]:
                continue
            for radius, limit, time_limit in ((0, 80, 0.1), (1, 180, 0.25), (2, 320, 0.5), (3, 420, 0.8)):
                block = edge_block(edge, neighbors, fixed, radius)
                if len(block) > limit:
                    continue
                solution = solve_component(
                    block,
                    assignment,
                    neighbors,
                    fixed,
                    adj,
                    closed,
                    sizes,
                    time_limit=time_limit,
                    max_nodes=limit,
                )
                if solution is None:
                    continue
                for vertex, part in solution.items():
                    old_part = assignment[vertex]
                    assignment[vertex] = part
                    sizes[old_part] -= 1
                    sizes[part] += 1
                solved += 1
                break

        if solved == 0:
            break

    return sizes


def hard_balanced_assignment(num_nodes, nets, fixed, adj):
    neighbors = build_neighbors(num_nodes, nets)
    assignment = fixed_bfs_initial_assignment(num_nodes, fixed, neighbors)
    sizes = min_conflicts_balance(assignment, nets, fixed, adj, rounds=20)
    sizes = count_sizes(assignment, len(adj))

    for round_id in range(20):
        single_vertex_repair(assignment, nets, fixed, adj, neighbors, sizes, round_id)

    for round_id in range(15):
        pair_moved = pair_edge_repair(assignment, nets, fixed, adj, neighbors, sizes, round_id)
        single_moved = single_vertex_repair(assignment, nets, fixed, adj, neighbors, sizes, round_id + 30)
        _, bad = evaluate(nets, assignment, adj)
        if bad == 0 or (pair_moved == 0 and single_moved == 0):
            break

    sizes = balance_without_more_violations(assignment, nets, fixed, adj, max_rounds=10)
    sizes = conflict_subgraph_recolor(assignment, nets, fixed, adj, neighbors, sizes, rounds=25)
    sizes = edge_csp_repair(assignment, nets, fixed, adj, neighbors, sizes, max_edges_per_pass=2500)
    return assignment, sizes


def fixed_violations(assignment, fixed):
    return sum(1 for vertex, part in fixed.items() if assignment[vertex] != part)


def main():
    adj, _ = read_topology(ROOT / "benchmark_final" / "topology" / "MFS2")
    optimal = load_optimal_mfs2()
    out_dir = ROOT / "results" / "stage3_hard_balanced"
    rows = [
        "# 阶段三：均衡低违规对照",
        "",
        "## 方法说明",
        "",
        "该实验用于修正软拓扑优化中拓扑违规过多的问题。流程为：固定点多源传播生成初始分区，min-conflicts 降低局部冲突，再交替执行单点移动、冲突边成对移动、保守均衡、冲突子图重着色和逐边局部 CSP 修复。固定节点在全过程中不允许移动。",
        "",
        "该版本优先降低拓扑违规，并保留相对均衡的分区规模。若仍存在少量拓扑违规，报告中直接列出，不把它写成完全满足硬约束。",
        "",
        "| 测试集 | 未优化割代价 | 前一步割代价 | 软拓扑割代价 | 硬修复割代价 | 参考割代价 | 相对未优化提升 | 相对前一步提升 | 相对参考差距 | 参考区间完成度 | 软拓扑违规 | 硬修复违规 | 违规下降 | 固定违规 | 最大分区 | 最小分区 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for name, path in generated_cases():
        num_nodes, nets, fixed = read_case(path)
        assignment, sizes = hard_balanced_assignment(num_nodes, nets, fixed, adj)
        cut, bad = evaluate(nets, assignment, adj)
        fixed_bad = fixed_violations(assignment, fixed)
        opt = optimal.get(name)
        unoptimized = UNOPTIMIZED_CUT.get(name)
        previous = PREVIOUS_CUT.get(name)
        soft_cut = SOFT_TOPO_CUT.get(name)
        soft_bad = SOFT_TOPO_BAD.get(name)
        bad_drop = pct_improve(soft_bad, bad)

        part_file = out_dir / f"{name}_hard_balanced_partition.txt"
        part_file.parent.mkdir(parents=True, exist_ok=True)
        part_file.write_text("\n".join(str(part) for part in assignment) + "\n", encoding="utf-8")

        rows.append(
            f"| {name} | {fmt(unoptimized)} | {fmt(previous)} | {fmt(soft_cut)} | {cut} | {fmt(opt)} | "
            f"{pct_improve(unoptimized, cut)} | {pct_improve(previous, cut)} | {pct_gap_to_opt(cut, opt)} | "
            f"{opt_completion(unoptimized, cut, opt)} | {fmt(soft_bad)} | {bad} | {bad_drop} | "
            f"{fixed_bad} | {max(sizes)} | {min(sizes)} |"
        )
        write_report(out_dir / "report.md", rows)
        print(f"{name}: cut={cut}, topo_bad={bad}, fixed_bad={fixed_bad}, max={max(sizes)}, min={min(sizes)}", flush=True)


if __name__ == "__main__":
    main()

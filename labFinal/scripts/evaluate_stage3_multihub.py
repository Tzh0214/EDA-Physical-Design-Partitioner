import sys

from common import ROOT, fmt, generated_cases, load_optimal_mfs2, pct_gap_to_opt, pct_improve, write_report
from topo_utils import (
    read_case,
    read_topology,
    build_neighbors,
    evaluate,
    min_conflicts_balance,
    batch_expand_from_hub,
    balance_without_more_violations,
)
from topo_repair import (
    UNOPTIMIZED_CUT,
    PREVIOUS_CUT,
    count_sizes,
    fixed_violations,
    local_csp_repair,
)
from topo_refine import legal_cut_refinement, strict_legal_spread
from evaluate_stage3_hard_balanced import edge_csp_repair


LIGHT_SPREAD_FACTOR = 1.2
DEFAULT_HUBS = [4, 5, 8, 27]


def hub_proxy_scores(nets, fixed, adj):
    scores = []
    degree = [sum(1 for value in row if value) - 1 for row in adj]
    for hub in range(len(adj)):
        bad = 0
        cut = 0
        for net in nets:
            if len(net) != 2:
                continue
            a, b = net
            pa = fixed.get(a, hub)
            pb = fixed.get(b, hub)
            if pa != pb:
                cut += 1
            if not adj[pa][pb]:
                bad += 1
        scores.append((bad, cut, -degree[hub], hub))
    return sorted(scores)


def candidate_hubs(nets, fixed, adj, top_k=8):
    scores = hub_proxy_scores(nets, fixed, adj)
    best_hub = scores[0][3]
    candidates = {best_hub}
    candidates.update(score[3] for score in scores[:top_k])
    candidates.update(part for part, ok in enumerate(adj[best_hub]) if ok)
    return sorted(candidates)


def forced_initial_assignment(num_nodes, fixed, neighbors, closed, hub):
    assignment = [hub] * num_nodes
    for vertex, part in fixed.items():
        assignment[vertex] = part

    for vertex in range(num_nodes):
        if vertex in fixed:
            continue
        allowed = set(range(len(closed)))
        has_fixed_neighbor = False
        for other in neighbors[vertex]:
            if other in fixed:
                allowed &= closed[fixed[other]]
                has_fixed_neighbor = True
        if has_fixed_neighbor and allowed:
            assignment[vertex] = min(allowed, key=lambda part: (part != hub, part))
    return assignment


def run_forced_hub(num_nodes, nets, fixed, adj, closed, neighbors, hub):
    assignment = forced_initial_assignment(num_nodes, fixed, neighbors, closed, hub)
    sizes = min_conflicts_balance(assignment, nets, fixed, adj)
    sizes = batch_expand_from_hub(assignment, nets, fixed, adj)
    sizes = balance_without_more_violations(assignment, nets, fixed, adj)
    sizes = count_sizes(assignment, len(adj))

    repaired = local_csp_repair(assignment, nets, fixed, adj, closed, neighbors, sizes)
    cut, topo_bad = evaluate(nets, assignment, adj)
    if topo_bad != 0:
        sizes = edge_csp_repair(assignment, nets, fixed, adj, neighbors, sizes, max_passes=8)
        cut, topo_bad = evaluate(nets, assignment, adj)
    if topo_bad == 0:
        sizes = balance_without_more_violations(assignment, nets, fixed, adj, max_rounds=10)
        sizes, moved = legal_cut_refinement(assignment, fixed, neighbors, adj, sizes)

        candidate = assignment.copy()
        candidate_sizes, spread_moved, _ = strict_legal_spread(
            candidate, fixed, neighbors, adj, factor=LIGHT_SPREAD_FACTOR, max_rounds=8
        )
        candidate_sizes, refine_moved = legal_cut_refinement(candidate, fixed, neighbors, adj, candidate_sizes)
        candidate_cut, candidate_topo_bad = evaluate(nets, candidate, adj)
        if candidate_topo_bad == 0 and candidate_cut <= evaluate(nets, assignment, adj)[0]:
            assignment = candidate
            sizes = candidate_sizes
            moved += spread_moved + refine_moved
    else:
        moved = 0

    cut, topo_bad = evaluate(nets, assignment, adj)
    fixed_bad = fixed_violations(assignment, fixed)
    return {
        "hub": hub,
        "assignment": assignment,
        "sizes": sizes,
        "cut": cut,
        "topo_bad": topo_bad,
        "fixed_bad": fixed_bad,
        "repaired": repaired,
        "moved": moved,
    }


def result_key(result):
    return (
        result["fixed_bad"],
        result["topo_bad"],
        result["cut"],
        max(result["sizes"]),
        result["hub"],
    )


def main():
    adj, closed = read_topology(ROOT / "benchmark_final" / "topology" / "MFS2")
    optimal = load_optimal_mfs2()
    full_search = "--full" in sys.argv
    out_dir = ROOT / "results" / "stage3_multihub"
    rows = [
        "# 阶段三：多 hub 严格拓扑搜索",
        "",
        "## 方法说明",
        "",
        "该实验在严格拓扑流程外层增加多起点搜索。默认使用前期搜索筛选出的有效 hub 集合 4、5、8、27；如需更宽搜索，可添加 --full 参数。每个候选都经过严格拓扑修复、合法 cut refinement 和不变差轻量扩散，最后按固定违规、拓扑违规、cut 的字典序选择最好结果。",
        "",
        "| 测试集 | 候选数 | 最佳Hub | 未优化割代价 | 前一步割代价 | 多Hub割代价 | 参考割代价 | 相对前一步提升 | 相对参考差距 | 拓扑违规 | 固定违规 | 最大分区 | 最小分区 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for name, path in generated_cases():
        num_nodes, nets, fixed = read_case(path)
        neighbors = build_neighbors(num_nodes, nets)
        hubs = candidate_hubs(nets, fixed, adj) if full_search else DEFAULT_HUBS
        best = None
        for hub in hubs:
            result = run_forced_hub(num_nodes, nets, fixed, adj, closed, neighbors, hub)
            if best is None or result_key(result) < result_key(best):
                best = result
            print(
                f"{name} hub={hub}: cut={result['cut']}, topo={result['topo_bad']}, "
                f"fixed={result['fixed_bad']}, best={best['cut']}",
                flush=True,
            )

        part_file = out_dir / f"{name}_multihub_partition.txt"
        part_file.parent.mkdir(parents=True, exist_ok=True)
        part_file.write_text("\n".join(str(part) for part in best["assignment"]) + "\n", encoding="utf-8")

        previous = PREVIOUS_CUT.get(name)
        opt = optimal.get(name)
        rows.append(
            f"| {name} | {len(hubs)} | {best['hub']} | {fmt(UNOPTIMIZED_CUT.get(name))} | "
            f"{fmt(previous)} | {best['cut']} | {fmt(opt)} | {pct_improve(previous, best['cut'])} | "
            f"{pct_gap_to_opt(best['cut'], opt)} | {best['topo_bad']} | {best['fixed_bad']} | "
            f"{max(best['sizes'])} | {min(best['sizes'])} |"
        )
        write_report(out_dir / "report.md", rows)
        print(
            f"{name}: best_hub={best['hub']}, cut={best['cut']}, topo={best['topo_bad']}, "
            f"fixed={best['fixed_bad']}",
            flush=True,
        )


if __name__ == "__main__":
    main()

from common import (
    ROOT,
    compile_project,
    fmt,
    load_optimal_mfs1,
    opt_completion,
    parse_limit_arg,
    pct_gap_to_opt,
    pct_improve,
    run_main,
    titan_cases,
    write_report,
)


def lookup_optimal(optimal, name):
    if name == "sparcT1_core":
        return optimal.get("spareT1_core")
    return optimal.get(name)


def base_lines():
    return [
        "# MFS1 + Titan23 结果",
        "",
        "## 实验设置",
        "",
        "- 本实验使用课程资料中的 MFS1 参考表，对 Titan23 数据集进行测试。",
        "- K 取 MFS1 拓扑节点数，即 K=8。",
        "- 对比对象包括：未优化结果、无拓扑多路划分结果、加载 MFS1 拓扑后的结果、课程资料参考结果。",
        "- 拓扑违规数按同一线网内任意两个已出现分区是否直接相邻统计。",
        "- 运行不设置时间上限，所有本地存在的数据均输出结果。",
        "- 课程参考表中的 `spareT1_core` 与本地数据文件 `sparcT1_core` 对应。",
        "",
        "## 割代价对比",
        "",
        "| 测试集 | K | 未优化割代价 | 无拓扑割代价 | MFS1拓扑割代价 | 参考割代价 | 相对未优化提升 | 相对无拓扑提升 | 相对参考差距 | 参考区间完成度 | 拓扑违规数 | 固定违规数 | 耗时(s) | 状态 |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]


def run_tests():
    print("正在编译 MFS1 + Titan23 程序 ...", flush=True)
    compile_project()

    optimal = load_optimal_mfs1()
    topo = ROOT / "benchmark_final" / "topology" / "MFS1"
    result_dir = ROOT / "results" / "mfs1_titan23"
    out = result_dir / "report.md"
    rows = base_lines()
    write_report(out, rows)

    print("\n========== MFS1 + Titan23 ==========", flush=True)
    for name, path in titan_cases(parse_limit_arg()):
        previous = run_main(path, k=8)
        current = run_main(
            path,
            k=8,
            topo_path=topo,
            timeout=None,
            save_to=result_dir / f"{name}_mfs1_partition.txt",
        )
        opt = lookup_optimal(optimal, name)
        rows.append(
            f"| {name} | 8 | {fmt(previous['initial_cut'])} | {fmt(previous['cut'])} | "
            f"{fmt(current['cut'])} | {fmt(opt)} | "
            f"{pct_improve(previous['initial_cut'], current['cut'])} | "
            f"{pct_improve(previous['cut'], current['cut'])} | "
            f"{pct_gap_to_opt(current['cut'], opt)} | "
            f"{opt_completion(previous['initial_cut'], current['cut'], opt)} | "
            f"{fmt(current['topo_violations'])} | {fmt(current['fixed_violations'])} | "
            f"{fmt(current['time'])} | 完成 |"
        )
        write_report(out, rows)
        print(
            f"{name}: 无拓扑={fmt(previous['cut'])}, MFS1拓扑={fmt(current['cut'])}, "
            f"拓扑违规={fmt(current['topo_violations'])}, 状态=完成",
            flush=True,
        )

    rows.extend(
        [
            "",
            "低于参考割代价的行仍需结合拓扑违规数判断。若拓扑违规数不为 0，则不能写成严格优于参考方法。",
        ]
    )
    write_report(out, rows)
    print(f"\nMFS1 + Titan23 结果写入：{out}", flush=True)


if __name__ == "__main__":
    run_tests()

from common import (
    ROOT,
    compile_project,
    fmt,
    generated_cases,
    load_optimal_mfs2,
    opt_completion,
    parse_limit_arg,
    pct_gap_to_opt,
    pct_improve,
    run_main,
    write_report,
)


def run_tests():
    print("正在编译阶段三程序：拓扑约束优化 ...")
    compile_project()

    optimal = load_optimal_mfs2()
    topo = ROOT / "benchmark_final" / "topology" / "MFS2"
    rows = [
        "# 阶段三：拓扑约束优化",
        "",
        "## 实验设置",
        "",
        "- 本阶段在前一步多路划分与固定约束基础上加载 MFS2 拓扑文件。",
        "- 对比对象包括：未优化结果、前一步优化结果、本阶段拓扑优化结果、课程资料参考结果。",
        "- 除割代价外，单独统计拓扑违规数和固定违规数，用于说明约束处理效果。",
        "",
        "## 割代价对比",
        "",
        "| 测试集 | K | 未优化割代价 | 前一步割代价 | 阶段三割代价 | 参考割代价 | 相对未优化提升 | 相对前一步提升 | 相对参考差距 | 参考区间完成度 | 耗时(s) |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    constraint_rows = [
        "",
        "## 约束指标对比",
        "",
        "| 测试集 | 拓扑违规数 | 固定违规数 | 固定约束检查 | 说明 |",
        "| :--- | ---: | ---: | :---: | :--- |",
    ]

    print("\n========== 阶段三：拓扑约束优化 ==========")
    for name, path in generated_cases(parse_limit_arg()):
        previous = run_main(path, k=43)
        result_dir = ROOT / "results" / "stage3_topo_constraint"
        current = run_main(
            path,
            k=43,
            topo_path=topo,
            timeout=3600,
            save_to=result_dir / f"{name}_stage3_partition.txt",
        )
        opt = optimal.get(name)
        rows.append(
            f"| {name} | 43 | {fmt(previous['initial_cut'])} | {fmt(previous['cut'])} | "
            f"{fmt(current['cut'])} | {fmt(opt)} | "
            f"{pct_improve(previous['initial_cut'], current['cut'])} | "
            f"{pct_improve(previous['cut'], current['cut'])} | "
            f"{pct_gap_to_opt(current['cut'], opt)} | "
            f"{opt_completion(previous['initial_cut'], current['cut'], opt)} | "
            f"{fmt(current['time'])} |"
        )
        fixed_ok = "通过" if current["fixed_violations"] == 0 else "未通过"
        note = "拓扑代价已纳入移动收益，违规数用于后续分析"
        constraint_rows.append(
            f"| {name} | {fmt(current['topo_violations'])} | {fmt(current['fixed_violations'])} | {fixed_ok} | {note} |"
        )
        print(
            f"{name}: 前一步={fmt(previous['cut'])}, 阶段三={fmt(current['cut'])}, "
            f"拓扑违规={fmt(current['topo_violations'])}"
        )

    out = ROOT / "results" / "stage3_topo_constraint" / "report.md"
    write_report(out, rows + constraint_rows)
    print(f"\n阶段三结果写入：{out}")


if __name__ == "__main__":
    run_tests()

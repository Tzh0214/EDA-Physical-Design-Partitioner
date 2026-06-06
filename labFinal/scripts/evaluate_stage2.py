from common import (
    ROOT,
    compile_project,
    fmt,
    generated_cases,
    parse_limit_arg,
    pct_improve,
    run_main,
    write_report,
)


def run_tests():
    print("正在编译阶段二程序：固定约束检查 ...")
    compile_project()

    rows = [
        "# 阶段二：固定节点约束",
        "",
        "## 实验设置",
        "",
        "- 本阶段检查固定节点约束，即输入文件中固定到某个 FPGA 的元件不能被移动到其他划分。",
        "- 割代价与未优化和前一步优化进行对比；固定违规数单独列出。",
        "- 本阶段没有加载拓扑硬约束，不与课程参考割代价作同参数比较。",
        "- 若固定违规数为 0，说明固定约束在初始化和局部搜索移动过程中均被保留。",
        "",
        "## 割代价对比",
        "",
        "| 测试集 | K | 未优化割代价 | 前一步割代价 | 阶段二割代价 | 相对未优化提升 | 相对前一步提升 |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    constraint_rows = [
        "",
        "## 固定约束检查",
        "",
        "| 测试集 | 固定违规数 | 检查结果 | 耗时(s) |",
        "| :--- | ---: | :---: | ---: |",
    ]

    print("\n========== 阶段二：固定约束 ==========")
    for name, path in generated_cases(parse_limit_arg()):
        result_dir = ROOT / "results" / "stage2_fixed_constraint"
        previous = run_main(path, k=43, save_to=result_dir / f"{name}_stage2_partition.txt")
        current = previous
        rows.append(
            f"| {name} | 43 | {fmt(current['initial_cut'])} | {fmt(previous['cut'])} | "
            f"{fmt(current['cut'])} | "
            f"{pct_improve(current['initial_cut'], current['cut'])} | "
            f"{pct_improve(previous['cut'], current['cut'])} |"
        )
        ok = "通过" if current["fixed_violations"] == 0 else "未通过"
        constraint_rows.append(
            f"| {name} | {fmt(current['fixed_violations'])} | {ok} | {fmt(current['time'])} |"
        )
        print(f"{name}: 阶段二割代价={fmt(current['cut'])}, 固定违规={fmt(current['fixed_violations'])}")

    out = ROOT / "results" / "stage2_fixed_constraint" / "report.md"
    write_report(out, rows + constraint_rows)
    print(f"\n阶段二结果写入：{out}")


if __name__ == "__main__":
    run_tests()

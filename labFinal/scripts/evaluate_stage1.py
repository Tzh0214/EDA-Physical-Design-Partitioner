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
    print("正在编译阶段一程序：基础多路划分 ...")
    compile_project()

    rows = [
        "# 阶段一：基础多路划分",
        "",
        "## 实验设置",
        "",
        "- 本阶段作为大实验的第一个优化版本，目标是从未优化的随机均衡划分出发，执行 K-way 局部搜索。",
        "- 对比对象包括：未优化结果和本阶段优化结果。",
        "- 本阶段没有加载拓扑硬约束，不与课程参考割代价作同参数比较。",
        "",
        "## 割代价对比",
        "",
        "| 测试集 | K | 未优化割代价 | 阶段一割代价 | 相对未优化提升 | 固定违规数 | 耗时(s) |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    print("\n========== 阶段一：基础多路划分 ==========")
    for name, path in generated_cases(parse_limit_arg()):
        result_dir = ROOT / "results" / "stage1_naive_kway"
        current = run_main(path, k=43, save_to=result_dir / f"{name}_stage1_partition.txt")
        rows.append(
            f"| {name} | 43 | {fmt(current['initial_cut'])} | {fmt(current['cut'])} | "
            f"{pct_improve(current['initial_cut'], current['cut'])} | "
            f"{fmt(current['fixed_violations'])} | {fmt(current['time'])} |"
        )
        print(f"{name}: 未优化={fmt(current['initial_cut'])}, 阶段一={fmt(current['cut'])}")

    out = ROOT / "results" / "stage1_naive_kway" / "report.md"
    write_report(out, rows)
    print(f"\n阶段一结果写入：{out}")


if __name__ == "__main__":
    run_tests()

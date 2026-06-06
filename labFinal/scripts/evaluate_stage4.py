import os

from common import (
    ROOT,
    compile_project,
    fmt,
    generated_cases,
    pct_improve,
    run_main,
    write_report,
)


def run_tests():
    print("正在编译阶段四程序：基础划分算法并行化对比 ...")
    compile_project()

    max_threads = min(4, os.cpu_count() or 2)
    rows = [
        "# 阶段四：基础划分算法并行化对比",
        "",
        "## 实验设置",
        "",
        "- 本阶段对应实验要求中的“并行化实验一划分算法”。",
        "- 基础多路划分每轮先并行计算节点移动收益，再按固定节点顺序提交可行移动。",
        "- 固定随机数种子下，单线程和多线程应得到相同割代价，用于检查确定性。",
        "- 对比对象为 `Generated case1~case8` 的单线程和多线程运行时间。",
        "",
        "## 并行化对比",
        "",
        "| 测试集 | K | 单线程割代价 | 多线程割代价 | 单线程耗时(s) | 多线程耗时(s) | 加速比 | 耗时降低比例 | 结果一致 |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]

    print("\n========== 阶段四：基础划分算法并行化 ==========")
    for name, path in generated_cases():
        result_dir = ROOT / "results" / "stage4_parallel"
        serial = run_main(path, k=43, threads=1)
        parallel = run_main(
            path,
            k=43,
            threads=max_threads,
            save_to=result_dir / f"{name}_stage4_parallel_partition.txt",
        )
        stable = "是" if serial["cut"] == parallel["cut"] else "否"
        speedup = "-"
        if serial["time"] and parallel["time"]:
            speedup = f"{serial['time'] / parallel['time']:.2f}x"
        rows.append(
            f"| {name} | 43 | {fmt(serial['cut'])} | {fmt(parallel['cut'])} | "
            f"{fmt(serial['time'])} | {fmt(parallel['time'])} | {speedup} | "
            f"{pct_improve(serial['time'], parallel['time'])} | {stable} |"
        )
        print(
            f"{name}: 单线程={fmt(serial['time'])}s, 多线程={fmt(parallel['time'])}s, 结果一致={stable}"
        )

    rows.append("")
    rows.append(f"多线程运行使用 `OMP_NUM_THREADS={max_threads}`。")
    rows.append("该阶段并行化的是基础划分算法中的候选移动收益计算；移动提交仍按固定顺序执行，因此结果保持一致。")
    rows.append("完整大实验还包含严格拓扑搜索、多 hub 外层搜索等步骤，阶段四加速比不能直接等同于完整流程加速比。")

    out = ROOT / "results" / "stage4_parallel" / "report.md"
    write_report(out, rows)
    print(f"\n阶段四结果写入：{out}")


if __name__ == "__main__":
    run_tests()

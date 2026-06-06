from pathlib import Path

from common import (
    ROOT,
    compile_project,
    fmt,
    load_optimal_mfs1,
    opt_completion,
    pct_gap_to_opt,
    pct_improve,
    run_main,
    titan_cases,
    write_report,
)
from evaluate_mfs1_titan23 import lookup_optimal


RESULT_DIR = ROOT / "results" / "mfs1_titan23"
REPORT = RESULT_DIR / "report.md"


def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def read_existing_rows():
    rows = {}
    if not REPORT.exists():
        return rows

    for line in REPORT.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("| :"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 14 or cells[0] == "测试集":
            continue
        rows[cells[0]] = cells
    return rows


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


def row_from_metrics(name, previous, current, opt):
    return [
        name,
        "8",
        fmt(previous["initial_cut"]),
        fmt(previous["cut"]),
        fmt(current["cut"]),
        fmt(opt),
        pct_improve(previous["initial_cut"], current["cut"]),
        pct_improve(previous["cut"], current["cut"]),
        pct_gap_to_opt(current["cut"], opt),
        opt_completion(previous["initial_cut"], current["cut"], opt),
        fmt(current["topo_violations"]),
        fmt(current["fixed_violations"]),
        fmt(current["time"]),
        "完成",
    ]


def write_rows(rows_by_name, ordered_names):
    lines = base_lines()
    for name in ordered_names:
        cells = rows_by_name[name]
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(
        [
            "",
            "低于参考割代价的行仍需结合拓扑违规数判断。若拓扑违规数不为 0，则不能写成严格优于参考方法。",
        ]
    )
    write_report(REPORT, lines)


def main():
    compile_project()
    optimal = load_optimal_mfs1()
    topo = ROOT / "benchmark_final" / "topology" / "MFS1"
    rows = read_existing_rows()
    ordered = []

    for name, path in titan_cases():
        ordered.append(name)
        out_file = RESULT_DIR / f"{name}_mfs1_partition.txt"
        existing = rows.get(name)
        if existing and is_number(existing[4]) and out_file.exists():
            print(f"{name}: 已有结果，跳过", flush=True)
            continue

        print(f"{name}: 开始运行", flush=True)
        previous = run_main(path, k=8, timeout=None)
        current = run_main(
            path,
            k=8,
            topo_path=topo,
            timeout=None,
            save_to=out_file,
        )
        opt = lookup_optimal(optimal, name)
        rows[name] = row_from_metrics(name, previous, current, opt)
        write_rows(rows, [item for item in ordered if item in rows])
        print(
            f"{name}: 完成, cut={fmt(current['cut'])}, "
            f"topo={fmt(current['topo_violations'])}, time={fmt(current['time'])}",
            flush=True,
        )

    write_rows(rows, [name for name in ordered if name in rows])


if __name__ == "__main__":
    main()

import os
import sys
import json
import subprocess

def main():
    print("[Info] 正在编译源码...")
    ret = os.system("g++ -O3 -o main main.cpp solution.cpp Graph.cpp Net.cpp Node.cpp evaluate.cpp")
    if ret != 0:
        print("[Error] 编译失败，请检查 C++ 语法！")
        sys.exit(1)

    # 载入标准答案（2%容限最优解）
    with open("optimal.json", "r", encoding="utf-8") as f:
        optimal_data = json.load(f)

    # 判决是运行所有还是单个
    if len(sys.argv) > 1:
        benchmarks = [sys.argv[1]]
    else:
        benchmarks = [f"benchmark/ibm{str(i).zfill(2)}.hgr" for i in range(1, 19)]

    print("\n========== Benchmark Results ==========\n")
    print(f"| {'测试集':<7} | {'顶点数':<7} | {'超边数':<7} | {'当前割代价':<10} | {'最优割代价(2%)':<12} | {'距离最优(%)':<10} |")
    print("|---------|---------|---------|------------|----------------|------------|")

    # 创建 Markdown 输出日志
    os.makedirs("results", exist_ok=True)
    report_lines = [
        "## Benchmark Results\n",
        "| 测试集 | 顶点数 | 超边数 | 当前割代价 | 最优割代价 (2%) | 距离最优差距 (%) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |"
    ]

    for bench in benchmarks:
        if not os.path.exists(bench):
            print(f"[Error] 找不到文件: {bench}")
            continue

        bench_key = os.path.basename(bench).split(".")[0]
        exe = "./main.exe" if os.path.exists("./main.exe") else "./main"
        
        # 运行二进制并捕获 stdout
        result = subprocess.run([exe, bench], capture_output=True, text=True)
        
        nodes, nets, my_cut = "-", "-", -1
        for line in result.stdout.split("\n"):
            if "Num nodes:" in line: nodes = line.split(":")[1].strip()
            if "Num nets:" in line: nets = line.split(":")[1].strip()
            if "Cut size:" in line:
                try:     my_cut = int(line.split(":")[1].strip())
                except:  pass
        
        # 计算比例
        opt_cut = optimal_data.get(bench_key, "-")
        diff_pct = "-"
        if my_cut != -1 and isinstance(opt_cut, int):
            diff = my_cut - opt_cut
            diff_pct = f"+{(diff / opt_cut * 100):.2f}%"

        # 终端打印 (格式化对齐)
        my_cut_str = str(my_cut) if my_cut != -1 else "Error"
        print(f"| {bench_key:<7} | {nodes:<7} | {nets:<7} | {my_cut_str:<10} | {opt_cut:<14} | {diff_pct:<10} |")
        
        # 收集 Markdown 输出
        report_lines.append(f"| {bench_key} | {nodes} | {nets} | {my_cut_str} | {opt_cut} | {diff_pct} |")

    # 导出 Markdown 报告
    with open("results/report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    print("\n[Info] 数据输出完毕。统计报告已保存至 results/report.md。\n")

if __name__ == "__main__":
    main()
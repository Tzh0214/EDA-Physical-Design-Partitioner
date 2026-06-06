# 大作业：拓扑约束多路划分

本目录为大作业代码。实验以 `Generated case1~case8 + MFS2` 为主，按以下顺序展开：未优化划分、基础多路划分、固定约束、拓扑约束、严格拓扑多起点搜索、并行化对比。

主要结果见：

```text
results/stage3_multihub/report.md
```

该结果中 `case1~case8` 均满足：

```text
固定违规 = 0
拓扑违规 = 0
```

相对前一步多路划分，全部数据集的 cut 都有明显下降。其中 `case1`、`case2`、`case4`、`case7` 与课程资料给出的参考值比较接近，其他数据集仍存在差距，原因见 `results/summary.md`。

## 目录结构

- `src/`, `include/`：C++17 源码。
- `scripts/`：运行、统计和报告生成脚本。
- `references/`：课程资料中的参考割代价。
- `results/`：实验结果、分区输出和中文报告。
- `paper/`：大作业论文 LaTeX 源文件。
- `benchmark_final/`：数据集放置目录，提交包中只保留目录和说明文件，不打包数据集。
- `大作业论文.pdf`：大作业论文。

## 数据集放置方式

数据集放到如下路径：

```text
labFinal/benchmark_final/
|-- topology/
|   |-- MFS1
|   |-- MFS2
|-- generated/
|   |-- case1
|   |-- ...
|   |-- case8
|-- titan23/
|   |-- <Titan23 benchmark files>
```

Generated 数据集使用 `MFS2` 拓扑。Titan23 + MFS1 作为另一组数据参考，不参与主结论。

提交包中的 `benchmark_final/` 目录为空目录结构，只用于提示数据放置位置。运行前需要把课程数据集解压并放入上述目录。

## 运行方式

Windows：

```cmd
run_all_experiments.bat
```

Linux / macOS：

```bash
chmod +x *.sh
./run_all_experiments.sh
```

上述脚本会依次运行：

1. 阶段一：基础多路划分。
2. 阶段二：固定约束检查。
3. 阶段三：软拓扑基线。
4. 阶段三：均衡低违规对照。
5. 阶段三：多 hub 严格拓扑搜索。
6. 阶段四：基础划分算法 OpenMP 并行化对比。

Titan23 + MFS1 数据量较大，只作为可选参考。运行方式为：

```cmd
run_supplement_titan23.bat
```

或：

```bash
./run_supplement_titan23.sh
```

## 分阶段运行

```cmd
1_run_stage1.bat
2_run_stage2.bat
3_run_stage3.bat
4_run_stage4.bat
```

阶段三保留三条结果线：

- `stage3_topo_constraint`：软拓扑基线，cut 较低但拓扑违规很多，用来说明软约束不足。
- `stage3_hard_balanced`：均衡低违规对照，分区规模较正常，拓扑违规下降约 94% 到 97%，但仍不是 0。
- `stage3_multihub`：主结果，默认使用 hub `4, 5, 8, 27` 做多起点严格搜索，固定违规和拓扑违规均为 0。若要扩大候选范围，可运行 `python scripts\evaluate_stage3_multihub.py --full`。

## 查看结果

先看总览：

```text
results/summary.md
```

各阶段结果：

- `results/stage1_naive_kway/report.md`
- `results/stage2_fixed_constraint/report.md`
- `results/stage3_topo_constraint/report.md`
- `results/stage3_hard_balanced/report.md`
- `results/stage3_multihub/report.md`
- `results/stage4_parallel/report.md`
- `results/data_check.md`

可选参考运行后会生成：

- `results/mfs1_titan23/report.md`

论文源文件：

- `paper/main.tex`

## 手动编译运行

```bash
make clean
make
./main benchmark_final/generated/case1 43 benchmark_final/topology/MFS2
```

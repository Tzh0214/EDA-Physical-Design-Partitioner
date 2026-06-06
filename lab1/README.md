# 小实验：二路图划分

本目录为小实验代码。程序实现基于 Fiduccia-Mattheyses 思想的二路图划分，并与给定最优参考结果进行对比。

## 目录结构

- `main.cpp`, `Graph.cpp`, `solution.cpp`, `evaluate.cpp`：主要实现。
- `benchmark/`：IBM 测试集放置目录，提交包中只保留目录和说明文件，不打包数据集。
- `optimal.json`：参考最优割代价。
- `results/`：自动生成的划分结果和报告。
- `Makefile`, `run.sh`, `run.bat`：自动化编译和运行脚本。

## 自动运行

## 数据集放置方式

提交包不包含数据集。运行前将小实验 IBM 测试集放入：

```text
lab1/benchmark/
|-- ibm01.hgr
|-- ibm02.hgr
|-- ...
```

目录中保留的 `README.md` 只用于说明数据放置方式。

Windows：

```cmd
run.bat
```

Linux / macOS：

```bash
chmod +x run.sh
./run.sh
```

运行单个测试集：

```cmd
run.bat benchmark\ibm01.hgr
```

```bash
./run.sh benchmark/ibm01.hgr
```

## 手动编译

```bash
make
./main benchmark/ibm01.hgr
```

重新生成统计报告：

```bash
make report
```

或：

```bash
python run_benchmarks.py
```

## 输出说明

运行后，`results/report.md` 保存统计表格，`results/<benchmark>_partition.txt` 保存每个测试集的划分结果。

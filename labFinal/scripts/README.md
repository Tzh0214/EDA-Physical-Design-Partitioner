# 脚本说明

## 主要脚本

- `evaluate_stage1.py`：阶段一基础多路划分。
- `evaluate_stage2.py`：阶段二固定约束检查。
- `evaluate_stage3.py`：阶段三软拓扑基线。
- `evaluate_stage3_hard_balanced.py`：阶段三均衡低违规对照。
- `evaluate_stage3_multihub.py`：阶段三多 hub 严格拓扑搜索。
- `evaluate_stage4.py`：OpenMP 并行化对比。
- `evaluate_mfs1_titan23.py`：Titan23 + MFS1 数据参考。
- `complete_mfs1_titan23.py`：补全 Titan23 + MFS1 中缺少分区文件的数据项。

## 公共函数

- `common.py`：通用运行、统计和报告函数。
- `topo_utils.py`：拓扑读取、case 读取、邻接表构建等基础函数。
- `topo_repair.py`：严格拓扑修复和局部 CSP 函数。
- `topo_refine.py`：合法扩散和合法 cut refinement 函数。

公共函数会被主要脚本导入，一般不单独运行。

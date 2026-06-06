#pragma once
#include "Graph.h"
#include <vector>
#include <string>

class Solution {
public:
    Graph* graph;
    int K;
    std::vector<int> partition_sizes;

    Solution(Graph* g, int k);
    void random_initialization();
    void optimize_naive();
    void gravity_initialization();
    void optimize_topo();
    int calculate_cut_size();
    int calculate_fixed_violations();
    int calculate_topo_violations();
    void print_eval_metrics();
    void write_result(const std::string& filename);
};

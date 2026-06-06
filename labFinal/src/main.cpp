#include "Graph.h"
#include "solution.h"
#include <iostream>
#include <chrono>

static bool ends_with(const std::string& text, const std::string& suffix) {
    if (text.size() < suffix.size()) return false;
    return text.compare(text.size() - suffix.size(), suffix.size(), suffix) == 0;
}

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cerr << "Usage: " << argv[0] << " <hgr_file> <num_partitions(K)> [topology_file]\n";
        return 1;
    }

    std::string filename = argv[1];
    int K = std::stoi(argv[2]);

    Graph graph;
    if (ends_with(filename, ".hgr")) {
        if (!graph.read_hgr(filename)) return 1;
    } else {
        if (!graph.read_case(filename)) return 1;
    }

    if (argc >= 4) {
        std::string topo_file = argv[3];
        if (!graph.read_topo(topo_file)) return 1;
    }

    auto start = std::chrono::high_resolution_clock::now();

    Solution sol(&graph, K);
    if (argc >= 4) {
        sol.gravity_initialization();
    } else {
        sol.random_initialization();
    }

    std::cout << "Initial Cut size: " << sol.calculate_cut_size() << "\n";
    if (argc >= 4) {
        sol.optimize_topo();
    } else {
        sol.optimize_naive();
    }

    auto end = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double> diff = end - start;

    sol.print_eval_metrics();
    std::cout << "Time: " << diff.count() << " s\n";
    sol.write_result("results/partition_out.txt");
    return 0;
}

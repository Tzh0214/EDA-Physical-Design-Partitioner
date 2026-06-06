#include "solution.h"
#include <iostream>
#include <fstream>
#include <random>
#include <algorithm>
#include <omp.h>

Solution::Solution(Graph* g, int k) : graph(g), K(k) {
    partition_sizes.resize(K, 0);
}

void Solution::random_initialization() {
    std::mt19937 rng(42);

    int max_p = K;
    for (int i = 1; i <= graph->num_nodes; ++i) {
        if (graph->nodes[i].is_fixed && graph->nodes[i].fixed_partition >= max_p) {
            max_p = graph->nodes[i].fixed_partition + 1;
        }
    }
    K = max_p;
    partition_sizes.assign(K, 0);

    std::vector<int> free_nodes;
    free_nodes.reserve(graph->num_nodes);

    for (int i = 1; i <= graph->num_nodes; ++i) {
        if (graph->nodes[i].is_fixed) {
            int p = graph->nodes[i].fixed_partition;
            graph->nodes[i].partition = p;
            if (p >= 0 && p < K) {
                partition_sizes[p]++;
            } else {
                std::cerr << "p=" << p << " is out of bounds for K=" << K << "\n";
            }
        } else {
            free_nodes.push_back(i);
        }
    }

    std::shuffle(free_nodes.begin(), free_nodes.end(), rng);
    int idx = 0;
    for (int v : free_nodes) {
        int p = idx % K;
        graph->nodes[v].partition = p;
        if (p >= 0 && p < K) {
            partition_sizes[p]++;
        } else {
            std::cerr << "p=" << p << " is out of bounds for K=" << K << "\n";
        }
        idx++;
    }
}

int Solution::calculate_cut_size() {
    int cut_size = 0;
    #pragma omp parallel for reduction(+:cut_size) schedule(static)
    for (int i = 1; i <= graph->num_nets; ++i) {
        if (graph->nets[i].nodes.empty()) continue;
        int first_p = graph->nodes[graph->nets[i].nodes[0]].partition;
        for (int u : graph->nets[i].nodes) {
            if (graph->nodes[u].partition != first_p) {
                cut_size++;
                break;
            }
        }
    }
    return cut_size;
}

int Solution::calculate_fixed_violations() {
    int violations = 0;
    #pragma omp parallel for reduction(+:violations) schedule(static)
    for (int i = 1; i <= graph->num_nodes; ++i) {
        if (graph->nodes[i].is_fixed &&
            graph->nodes[i].partition != graph->nodes[i].fixed_partition) {
            violations++;
        }
    }
    return violations;
}

void Solution::optimize_naive() {
    int max_passes = 15;
    std::vector<std::vector<int>> net_dist(graph->num_nets + 1, std::vector<int>(K, 0));

    for (int i = 1; i <= graph->num_nets; ++i) {
        for (int u : graph->nets[i].nodes) {
            net_dist[i][graph->nodes[u].partition]++;
        }
    }

    int max_cap = static_cast<int>((graph->num_nodes / K) * 1.05) + 1;

    struct MoveCandidate {
        int vertex = -1;
        int old_part = -1;
        int new_part = -1;
        int gain = 0;
    };

    bool improved = true;
    for (int pass = 0; pass < max_passes && improved; ++pass) {
        improved = false;

        std::vector<int> node_order(graph->num_nodes);
        for (int i = 0; i < graph->num_nodes; ++i) node_order[i] = i + 1;
        std::shuffle(node_order.begin(), node_order.end(), std::mt19937(42 + pass));

        std::vector<MoveCandidate> candidates(node_order.size());

        #pragma omp parallel for schedule(dynamic, 256)
        for (int order_idx = 0; order_idx < static_cast<int>(node_order.size()); ++order_idx) {
            int v = node_order[order_idx];
            MoveCandidate candidate;
            candidate.vertex = v;

            if (graph->nodes[v].is_fixed) continue;

            int old_p = graph->nodes[v].partition;
            candidate.old_part = old_p;
            int best_p = old_p;
            int max_gain = 0;
            int score_old = 0;

            if (!graph->topo_dist.empty()) {
                for (int n_id : graph->nodes[v].nets) {
                    if (graph->nets[n_id].nodes.size() <= 1) continue;
                    int min_d = 1000000000;
                    for (int u : graph->nets[n_id].nodes) {
                        if (u == v) continue;
                        int pu = graph->nodes[u].partition;
                        min_d = std::min(min_d, graph->topo_dist[old_p][pu]);
                    }
                    score_old += min_d;
                }
            }

            for (int new_p = 0; new_p < K; ++new_p) {
                if (new_p == old_p) continue;
                int gain = 0;

                if (graph->topo_dist.empty()) {
                    for (int n_id : graph->nodes[v].nets) {
                        int c = 0;
                        for (int p = 0; p < K; ++p) {
                            if (net_dist[n_id][p] > 0) c++;
                        }
                        int c_after = c;
                        if (net_dist[n_id][old_p] == 1) c_after--;
                        if (net_dist[n_id][new_p] == 0) c_after++;
                        if ((c > 1) && (c_after <= 1)) gain++;
                        else if ((c <= 1) && (c_after > 1)) gain--;
                    }
                } else {
                    int score_new = 0;
                    for (int n_id : graph->nodes[v].nets) {
                        if (graph->nets[n_id].nodes.size() <= 1) continue;
                        int min_d = 1000000000;
                        for (int u : graph->nets[n_id].nodes) {
                            if (u == v) continue;
                            int pu = graph->nodes[u].partition;
                            min_d = std::min(min_d, graph->topo_dist[new_p][pu]);
                        }
                        score_new += min_d;
                    }
                    gain = score_old - score_new;
                }

                if (gain > max_gain && partition_sizes[new_p] + 1 <= max_cap) {
                    max_gain = gain;
                    best_p = new_p;
                }
            }

            candidate.new_part = best_p;
            candidate.gain = max_gain;
            candidates[order_idx] = candidate;
        }

        for (const MoveCandidate& candidate : candidates) {
            if (candidate.vertex < 0 || candidate.gain <= 0 || candidate.new_part == candidate.old_part) {
                continue;
            }

            int v = candidate.vertex;
            int old_p = candidate.old_part;
            int best_p = candidate.new_part;
            if (graph->nodes[v].is_fixed || graph->nodes[v].partition != old_p) continue;
            if (partition_sizes[best_p] + 1 > max_cap) continue;

            if (candidate.gain > 0) {
                for (int n_id : graph->nodes[v].nets) {
                    net_dist[n_id][old_p]--;
                    net_dist[n_id][best_p]++;
                }
                graph->nodes[v].partition = best_p;
                partition_sizes[old_p]--;
                partition_sizes[best_p]++;
                improved = true;
            }
        }
    }
}

int Solution::calculate_topo_violations() {
    if (graph->topo_dist.empty()) return 0;

    int violations = 0;
    #pragma omp parallel for reduction(+:violations) schedule(dynamic, 1024)
    for (int i = 1; i <= graph->num_nets; ++i) {
        if (graph->nets[i].nodes.empty()) continue;

        std::vector<int> parts;
        for (int u : graph->nets[i].nodes) {
            int p = graph->nodes[u].partition;
            if (std::find(parts.begin(), parts.end(), p) == parts.end()) {
                parts.push_back(p);
            }
        }
        if (parts.size() <= 1) continue;

        bool invalid = false;
        for (int a = 0; a < static_cast<int>(parts.size()) && !invalid; ++a) {
            for (int b = a + 1; b < static_cast<int>(parts.size()); ++b) {
                if (parts[a] != parts[b] && graph->topo_dist[parts[a]][parts[b]] != 1) {
                    invalid = true;
                    break;
                }
            }
        }
        if (invalid) violations++;
    }
    return violations;
}

void Solution::print_eval_metrics() {
    std::cout << "Cut size: " << calculate_cut_size() << "\n";
    if (graph->topo_dist.empty()) {
        std::cout << "Topo Violations: N/A\n";
    } else {
        std::cout << "Topo Violations: " << calculate_topo_violations() << "\n";
    }
    std::cout << "Fixed Violations: " << calculate_fixed_violations() << "\n";
}

void Solution::write_result(const std::string& filename) {
    std::ofstream fout(filename);
    for (int i = 1; i <= graph->num_nodes; ++i) {
        fout << graph->nodes[i].partition << "\n";
    }
}

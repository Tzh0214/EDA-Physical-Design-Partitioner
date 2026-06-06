#include "solution.h"
#include <iostream>
#include <vector>
#include <algorithm>
#include <random>
#include <omp.h>

static int calc_parts_mst(const Graph* graph, const std::vector<int>& parts) {
    int m = static_cast<int>(parts.size());
    if (m <= 1) return 0;

    std::vector<int> min_e(m, 1000000000);
    std::vector<bool> in_mst(m, false);
    min_e[0] = 0;
    int mst_weight = 0;

    for (int step = 0; step < m; ++step) {
        int u = -1;
        for (int j = 0; j < m; ++j) {
            if (!in_mst[j] && (u == -1 || min_e[j] < min_e[u])) u = j;
        }
        if (min_e[u] >= 1000000000) break;

        in_mst[u] = true;
        mst_weight += min_e[u];
        for (int v = 0; v < m; ++v) {
            if (!in_mst[v]) {
                int dist = graph->topo_dist[parts[u]][parts[v]];
                if (dist < min_e[v]) min_e[v] = dist;
            }
        }
    }
    return mst_weight;
}

static std::vector<int> parts_from_counts(const std::vector<int>& counts) {
    std::vector<int> parts;
    for (int p = 0; p < static_cast<int>(counts.size()); ++p) {
        if (counts[p] > 0) parts.push_back(p);
    }
    return parts;
}

static int topo_violation_from_parts(const Graph* graph, const std::vector<int>& parts) {
    if (parts.size() <= 1) return 0;
    for (int i = 0; i < static_cast<int>(parts.size()); ++i) {
        for (int j = i + 1; j < static_cast<int>(parts.size()); ++j) {
            if (parts[i] != parts[j] && graph->topo_dist[parts[i]][parts[j]] != 1) {
                return 1;
            }
        }
    }
    return 0;
}

static int cut_from_counts(const std::vector<int>& counts) {
    int used = 0;
    for (int c : counts) {
        if (c > 0) used++;
    }
    return used > 1 ? 1 : 0;
}

static int topo_violation_from_counts(const Graph* graph, const std::vector<int>& counts) {
    return topo_violation_from_parts(graph, parts_from_counts(counts));
}

void Solution::gravity_initialization() {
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
            if (p >= 0 && p < K) partition_sizes[p]++;
        } else {
            graph->nodes[i].partition = -1;
            free_nodes.push_back(i);
        }
    }

    std::shuffle(free_nodes.begin(), free_nodes.end(), rng);
    int max_cap = (graph->num_nodes / K) * 1.05 + 1;

    for (int v : free_nodes) {
        std::vector<int> attr(K, 0);
        bool has_neighbor = false;
        
        for (int n_id : graph->nodes[v].nets) {
            for (int u : graph->nets[n_id].nodes) {
                if (u != v) {
                    int p = graph->nodes[u].partition;
                    if (p != -1) {
                        attr[p]++;
                        has_neighbor = true;
                    }
                }
            }
        }

        int best_p = rng() % K;
        if (has_neighbor) {
            int max_attr = -1;
            int min_topo_dist = 1e9;
            for (int p = 0; p < K; ++p) {
                if (partition_sizes[p] >= max_cap) continue;
                if (attr[p] > max_attr) {
                    max_attr = attr[p];
                    best_p = p;
                    min_topo_dist = 1e9;
                } else if (attr[p] == max_attr) {
                    int d_sum = 0;
                    int valid = 0;
                    for(int n_id : graph->nodes[v].nets) {
                        for(int u : graph->nets[n_id].nodes) {
                            if(u != v && graph->nodes[u].partition != -1) {
                                d_sum += graph->topo_dist[p][graph->nodes[u].partition];
                                valid++;
                            }
                        }
                    }
                    if(valid > 0 && d_sum < min_topo_dist) {
                        min_topo_dist = d_sum;
                        best_p = p;
                    }
                }
            }
        } else {
            int min_cap = 1e9;
            for (int p = 0; p < K; ++p) {
                if (partition_sizes[p] < min_cap) {
                    min_cap = partition_sizes[p];
                    best_p = p;
                }
            }
        }

        if (partition_sizes[best_p] >= max_cap) {
            for (int p = 0; p < K; ++p) {
                if (partition_sizes[p] < max_cap) {
                    best_p = p;
                    break;
                }
            }
        }

        graph->nodes[v].partition = best_p;
        partition_sizes[best_p]++;
    }
}

void Solution::optimize_topo() {
    int max_passes = 12;
    int max_cap = static_cast<int>((graph->num_nodes / K) * 1.05) + 1;

    std::vector<std::vector<int>> net_dist(graph->num_nets + 1, std::vector<int>(K, 0));
    for (int i = 1; i <= graph->num_nets; ++i) {
        for (int u : graph->nets[i].nodes) {
            net_dist[i][graph->nodes[u].partition]++;
        }
    }

    auto run_pass = [&](int pass) {
        bool improved = false;
        std::vector<int> node_order(graph->num_nodes);
        for (int i = 0; i < graph->num_nodes; ++i) node_order[i] = i + 1;
        std::shuffle(node_order.begin(), node_order.end(), std::mt19937(1000 + pass));

        for (int v : node_order) {
            if (graph->nodes[v].is_fixed) continue;

            int old_p = graph->nodes[v].partition;
            int best_p = old_p;
            int best_score = -1000000000;
            int best_vio_gain = 0;
            int best_cut_gain = 0;

            for (int new_p = 0; new_p < K; ++new_p) {
                if (new_p == old_p) continue;
                if (partition_sizes[new_p] + 1 > max_cap) continue;

                int cut_gain = 0;
                int topo_gain = 0;
                int violation_gain = 0;

                for (int n_id : graph->nodes[v].nets) {
                    int c = 0;
                    for (int p = 0; p < K; ++p) {
                        if (net_dist[n_id][p] > 0) c++;
                    }

                    std::vector<int> new_counts = net_dist[n_id];
                    new_counts[old_p]--;
                    new_counts[new_p]++;

                    int c_after = 0;
                    for (int p = 0; p < K; ++p) {
                        if (new_counts[p] > 0) c_after++;
                    }

                    if ((c > 1) && (c_after <= 1)) cut_gain++;
                    else if ((c <= 1) && (c_after > 1)) cut_gain--;

                    std::vector<int> old_parts = parts_from_counts(net_dist[n_id]);
                    std::vector<int> new_parts = parts_from_counts(new_counts);
                    int old_vio = topo_violation_from_parts(graph, old_parts);
                    int new_vio = topo_violation_from_parts(graph, new_parts);
                    violation_gain += old_vio - new_vio;
                    topo_gain += calc_parts_mst(graph, old_parts) - calc_parts_mst(graph, new_parts);
                }

                int score = cut_gain * 1000 + violation_gain * 900 + topo_gain;
                bool acceptable = score > 0 && violation_gain >= -1;

                if (acceptable && score > best_score) {
                    best_score = score;
                    best_p = new_p;
                    best_vio_gain = violation_gain;
                    best_cut_gain = cut_gain;
                }
            }

            if (best_p != old_p && (best_vio_gain > 0 || best_cut_gain > 0)) {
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
        return improved;
    };

    for (int pass = 0; pass < max_passes; ++pass) {
        if (!run_pass(pass)) break;
    }

    int avg_size = graph->num_nodes / K;
    int repair_cap = static_cast<int>(avg_size * 3.00) + 10;
    int repair_passes = 20;

    for (int pass = 0; pass < repair_passes; ++pass) {
        bool changed = false;

        for (int n_id = 1; n_id <= graph->num_nets; ++n_id) {
            if (graph->nets[n_id].nodes.size() <= 1) continue;
            if (!topo_violation_from_counts(graph, net_dist[n_id])) continue;

            int best_node = -1;
            int best_part = -1;
            int best_score = -1000000000;

            for (int v : graph->nets[n_id].nodes) {
                if (graph->nodes[v].is_fixed) continue;
                int old_p = graph->nodes[v].partition;

                for (int new_p = 0; new_p < K; ++new_p) {
                    if (new_p == old_p) continue;
                    if (partition_sizes[new_p] + 1 > repair_cap) continue;

                    std::vector<int> fixed_net_counts = net_dist[n_id];
                    fixed_net_counts[old_p]--;
                    fixed_net_counts[new_p]++;
                    if (topo_violation_from_counts(graph, fixed_net_counts)) continue;
                    int current_net_parts = static_cast<int>(parts_from_counts(fixed_net_counts).size());

                    int violation_gain = 0;
                    int cut_gain = 0;
                    int topo_gain = 0;

                    for (int incident : graph->nodes[v].nets) {
                        std::vector<int> new_counts = net_dist[incident];
                        new_counts[old_p]--;
                        new_counts[new_p]++;

                        int old_vio = topo_violation_from_counts(graph, net_dist[incident]);
                        int new_vio = topo_violation_from_counts(graph, new_counts);
                        violation_gain += old_vio - new_vio;

                        cut_gain += cut_from_counts(net_dist[incident]) - cut_from_counts(new_counts);

                        std::vector<int> old_parts = parts_from_counts(net_dist[incident]);
                        std::vector<int> new_parts = parts_from_counts(new_counts);
                        topo_gain += calc_parts_mst(graph, old_parts) - calc_parts_mst(graph, new_parts);
                    }

                    int before_local = 0;
                    int after_local = 0;
                    for (int incident : graph->nodes[v].nets) {
                        std::vector<int> new_counts = net_dist[incident];
                        new_counts[old_p]--;
                        new_counts[new_p]++;
                        before_local += topo_violation_from_counts(graph, net_dist[incident]);
                        after_local += topo_violation_from_counts(graph, new_counts);
                    }

                    int allow_worse = pass < 6 ? 1 : 0;
                    if (after_local > before_local + allow_worse) continue;

                    int score = (before_local - after_local) * 100000
                              + violation_gain * 30000
                              + (current_net_parts == 1 ? 50000 : 0)
                              + cut_gain * 1000
                              + topo_gain;
                    if (score > best_score) {
                        best_score = score;
                        best_node = v;
                        best_part = new_p;
                    }
                }
            }

            if (best_node != -1) {
                int old_p = graph->nodes[best_node].partition;
                for (int incident : graph->nodes[best_node].nets) {
                    net_dist[incident][old_p]--;
                    net_dist[incident][best_part]++;
                }
                graph->nodes[best_node].partition = best_part;
                partition_sizes[old_p]--;
                partition_sizes[best_part]++;
                changed = true;
            }
        }

        if (!changed) break;
    }

    int conflict_passes = 80;
    int conflict_cap = graph->num_nodes;
    for (int pass = 0; pass < conflict_passes; ++pass) {
        std::vector<char> in_conflict(graph->num_nodes + 1, 0);
        for (int n_id = 1; n_id <= graph->num_nets; ++n_id) {
            if (!topo_violation_from_counts(graph, net_dist[n_id])) continue;
            for (int v : graph->nets[n_id].nodes) {
                if (!graph->nodes[v].is_fixed) in_conflict[v] = 1;
            }
        }

        std::vector<int> node_order;
        node_order.reserve(graph->num_nodes);
        for (int v = 1; v <= graph->num_nodes; ++v) {
            if (in_conflict[v]) node_order.push_back(v);
        }
        std::shuffle(node_order.begin(), node_order.end(), std::mt19937(5000 + pass));

        bool changed = false;
        for (int v : node_order) {
            int old_p = graph->nodes[v].partition;
            int before_vio = 0;
            int before_cut = 0;
            for (int n_id : graph->nodes[v].nets) {
                before_vio += topo_violation_from_counts(graph, net_dist[n_id]);
                before_cut += cut_from_counts(net_dist[n_id]);
            }

            int best_p = old_p;
            int best_vio = before_vio;
            int best_cut = before_cut;
            int best_topo = 1000000000;
            int best_balance = 1000000000;

            for (int new_p = 0; new_p < K; ++new_p) {
                if (new_p == old_p) continue;
                if (partition_sizes[new_p] + 1 > conflict_cap) continue;

                int after_vio = 0;
                int after_cut = 0;
                int after_topo = 0;
                for (int n_id : graph->nodes[v].nets) {
                    std::vector<int> new_counts = net_dist[n_id];
                    new_counts[old_p]--;
                    new_counts[new_p]++;
                    after_vio += topo_violation_from_counts(graph, new_counts);
                    after_cut += cut_from_counts(new_counts);
                    after_topo += calc_parts_mst(graph, parts_from_counts(new_counts));
                }
                int after_balance = partition_sizes[new_p] - partition_sizes[old_p];

                bool better = false;
                if (after_vio < best_vio) {
                    better = true;
                } else if (after_vio == best_vio && after_cut < best_cut) {
                    better = true;
                } else if (after_vio == best_vio && after_cut == best_cut && after_topo < best_topo) {
                    better = true;
                } else if (after_vio == best_vio && after_cut == best_cut &&
                           after_topo == best_topo && after_balance < best_balance) {
                    better = true;
                }

                if (better) {
                    best_p = new_p;
                    best_vio = after_vio;
                    best_cut = after_cut;
                    best_topo = after_topo;
                    best_balance = after_balance;
                }
            }

            bool accept_equal = pass < 40 && best_vio == before_vio;
            if (best_p != old_p && (best_vio < before_vio || accept_equal)) {
                for (int n_id : graph->nodes[v].nets) {
                    net_dist[n_id][old_p]--;
                    net_dist[n_id][best_p]++;
                }
                graph->nodes[v].partition = best_p;
                partition_sizes[old_p]--;
                partition_sizes[best_p]++;
                changed = true;
            }
        }

        if (!changed) break;
    }

    int contraction_passes = 12;
    for (int pass = 0; pass < contraction_passes; ++pass) {
        bool changed = false;

        for (int n_id = 1; n_id <= graph->num_nets; ++n_id) {
            if (graph->nets[n_id].nodes.size() != 2) continue;
            if (!topo_violation_from_counts(graph, net_dist[n_id])) continue;

            int a = graph->nets[n_id].nodes[0];
            int b = graph->nets[n_id].nodes[1];
            if (graph->nodes[a].is_fixed || graph->nodes[b].is_fixed) continue;

            int pa = graph->nodes[a].partition;
            int pb = graph->nodes[b].partition;
            if (pa == pb) continue;

            int best_node = -1;
            int best_part = -1;
            int best_after = 1000000000;
            int best_cut = 1000000000;

            for (int choice = 0; choice < 2; ++choice) {
                int v = choice == 0 ? a : b;
                int new_p = choice == 0 ? pb : pa;
                int old_p = graph->nodes[v].partition;

                int before_vio = 0;
                int after_vio = 0;
                int after_cut = 0;
                for (int incident : graph->nodes[v].nets) {
                    before_vio += topo_violation_from_counts(graph, net_dist[incident]);
                    std::vector<int> new_counts = net_dist[incident];
                    new_counts[old_p]--;
                    new_counts[new_p]++;
                    after_vio += topo_violation_from_counts(graph, new_counts);
                    after_cut += cut_from_counts(new_counts);
                }

                if (after_vio <= before_vio &&
                    (after_vio < best_after || (after_vio == best_after && after_cut < best_cut))) {
                    best_node = v;
                    best_part = new_p;
                    best_after = after_vio;
                    best_cut = after_cut;
                }
            }

            if (best_node != -1) {
                int old_p = graph->nodes[best_node].partition;
                for (int incident : graph->nodes[best_node].nets) {
                    net_dist[incident][old_p]--;
                    net_dist[incident][best_part]++;
                }
                graph->nodes[best_node].partition = best_part;
                partition_sizes[old_p]--;
                partition_sizes[best_part]++;
                changed = true;
            }
        }

        if (!changed) break;
    }

}

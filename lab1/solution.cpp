#include "solution.h"

void Solution::read_benchmark(Graph &graph, string benchmark_name) {
    ifstream file(benchmark_name);

    if(!file.is_open()) {
        cerr << "Failed to open the file!" << endl;
        exit(-1);
    }

    int edge_num, node_num;
    string line;
    getline(file >> ws, line);
    istringstream iss(line);
    iss >> edge_num;
    iss >> node_num;

    
    for(int i = 0; i < edge_num; i++) {
        getline(file, line);
        istringstream iss(line);
        int node_id;
        
        Net *net = graph.add_net(i);

        while(iss >> node_id) {
            Node *node = graph.get_or_create_node(node_id);
            node->add_net(net);
            net->add_node(node);
        }
        
    }

    file.close();
}

#include <algorithm>
#include <random>
#include <vector>
#include <list>
#include <math.h>

#include <omp.h>

void Solution::my_partition_algorithm(Graph &graph, vector<int> &part) {
    int num_nodes = graph.get_node_num();
    part.assign(num_nodes + 1, 0); 
    
    vector<int> node_ids;
    int max_degree = 0;
    for(auto node : graph.get_nodes()) {
        int id = node->get_index();
        node_ids.push_back(id);
        int deg = node->get_nets().size();
        if(deg > max_degree) max_degree = deg;
    }

    double epsilon = 0.02;
    int min_size = ceil((0.5 - epsilon) * num_nodes);
    int max_size = floor((0.5 + epsilon) * num_nodes);

    vector<int> best_global_part;
    int best_global_cut = 1e9;

    // Run multiple random restarts (e.g., 10 times) to find best partition
    
    for (int restart = 0; restart < 10; restart++) {
        vector<int> local_part(num_nodes + 1, 0);
        vector<int> local_node_ids = node_ids;

        // Initial random partition maintaining balance
        mt19937 rng(42 + restart);
        shuffle(local_node_ids.begin(), local_node_ids.end(), rng);
        
        int size0 = 0, size1 = 0;
        for(size_t i = 0; i < local_node_ids.size(); i++) {
            if(i < local_node_ids.size() / 2) {
                local_part[local_node_ids[i]] = 0;
                size0++;
            } else {
                local_part[local_node_ids[i]] = 1;
                size1++;
            }
        }

        bool improvement = true;
        while(improvement) {
            improvement = false;
        
        vector<int> gains(num_nodes + 1, 0);
        vector<bool> locked(num_nodes + 1, false);
        
        // initialize gains
        for(auto net : graph.get_nets()) {
            int k0 = 0, k1 = 0;
            for(auto node : net->get_nodes()) {
                if(local_part[node->get_index()] == 0) k0++;
                else k1++;
            }
            if(k0 == 0 || k1 == 0) {
                // If all in one partition, moving any node brings the net into the cut
                for(auto node : net->get_nodes()) gains[node->get_index()] -= 1;
            } else {
                if(k0 == 1) {
                    for(auto node : net->get_nodes()) {
                        if(local_part[node->get_index()] == 0) gains[node->get_index()] += 1;
                    }
                }
                if(k1 == 1) {
                    for(auto node : net->get_nodes()) {
                        if(local_part[node->get_index()] == 1) gains[node->get_index()] += 1;
                    }
                }
            }
        }
        
        // bucket structures
        vector<list<int>> bucket0(2 * max_degree + 1);
        vector<list<int>> bucket1(2 * max_degree + 1);
        vector<list<int>::iterator> iter_ptr(num_nodes + 1);
        int max_g0 = -max_degree, max_g1 = -max_degree;
        
        for(int id : local_node_ids) {
            int g = gains[id];
            int idx = g + max_degree;
            if(local_part[id] == 0) {
                bucket0[idx].push_front(id);
                iter_ptr[id] = bucket0[idx].begin();
                if(g > max_g0) max_g0 = g;
            } else {
                bucket1[idx].push_front(id);
                iter_ptr[id] = bucket1[idx].begin();
                if(g > max_g1) max_g1 = g;
            }
        }
        
        auto update_bucket = [&](int node_id, int old_g, int new_g) {
            if(locked[node_id]) return;
            int p = local_part[node_id];
            if(p == 0) {
                bucket0[old_g + max_degree].erase(iter_ptr[node_id]);
                bucket0[new_g + max_degree].push_front(node_id);
                iter_ptr[node_id] = bucket0[new_g + max_degree].begin();
                if(new_g > max_g0) max_g0 = new_g;
            } else {
                bucket1[old_g + max_degree].erase(iter_ptr[node_id]);
                bucket1[new_g + max_degree].push_front(node_id);
                iter_ptr[node_id] = bucket1[new_g + max_degree].begin();
                if(new_g > max_g1) max_g1 = new_g;
            }
            gains[node_id] = new_g;
        };

        vector<int> move_history;
        vector<int> gain_history;
        int max_prefix_gain = 0;
        int current_gain = 0;
        int best_step = -1;

        for(int step = 0; step < num_nodes; step++) {
            // Find max_g0 and max_g1 pointing to non-empty buckets
            while(max_g0 >= -max_degree && bucket0[max_g0 + max_degree].empty()) max_g0--;
            while(max_g1 >= -max_degree && bucket1[max_g1 + max_degree].empty()) max_g1--;
            
            int best_node = -1;
            int best_g = -max_degree - 1;
            
            // Check balance constraints before moving
            bool can_move_0_to_1 = (size0 - 1 >= min_size) && (size1 + 1 <= max_size);
            bool can_move_1_to_0 = (size1 - 1 >= min_size) && (size0 + 1 <= max_size);
            
            if(can_move_0_to_1 && can_move_1_to_0) {
                if(max_g0 >= max_g1) { best_node = bucket0[max_g0 + max_degree].front(); best_g = max_g0; }
                else { best_node = bucket1[max_g1 + max_degree].front(); best_g = max_g1; }
            } else if(can_move_0_to_1) {
                if(max_g0 >= -max_degree) { best_node = bucket0[max_g0 + max_degree].front(); best_g = max_g0; }
            } else if(can_move_1_to_0) {
                if(max_g1 >= -max_degree) { best_node = bucket1[max_g1 + max_degree].front(); best_g = max_g1; }
            }
            
            if(best_node == -1) break; // no legal moves
            
            // Move best_node
            locked[best_node] = true;
            move_history.push_back(best_node);
            gain_history.push_back(best_g);
            current_gain += best_g;
            if(current_gain > max_prefix_gain) {
                max_prefix_gain = current_gain;
                best_step = step;
            }
            
            int from_p = local_part[best_node];
            int to_p = 1 - from_p;
            
            if(from_p == 0) {
                bucket0[best_g + max_degree].pop_front();
                size0--; size1++;
            } else {
                bucket1[best_g + max_degree].pop_front();
                size1--; size0++;
            }
            local_part[best_node] = to_p;
            
            // Update gains
            Node* n = graph.get_node(best_node);
            for(Net *net : n->get_nets()) {
                int k_from = 0, k_to = 0;
                for(Node *u : net->get_nodes()) {
                    if(local_part[u->get_index()] == from_p) k_from++;
                    else k_to++;
                }
                
                // Before the move, k_from was k_from + 1, k_to was k_to - 1
                int old_k_from = k_from + 1;
                int old_k_to = k_to - 1;
                
                if(old_k_to == 0) {
                    for(Node *u : net->get_nodes()) {
                        if(!locked[u->get_index()]) update_bucket(u->get_index(), gains[u->get_index()], gains[u->get_index()] + 1);
                    }
                } else if(old_k_to == 1) {
                    for(Node *u : net->get_nodes()) {
                        if(local_part[u->get_index()] == to_p && !locked[u->get_index()]) {
                            update_bucket(u->get_index(), gains[u->get_index()], gains[u->get_index()] - 1);
                        }
                    }
                }
                
                if(k_from == 0) {
                    for(Node *u : net->get_nodes()) {
                        if(!locked[u->get_index()]) update_bucket(u->get_index(), gains[u->get_index()], gains[u->get_index()] - 1);
                    }
                } else if(k_from == 1) {
                    for(Node *u : net->get_nodes()) {
                        if(local_part[u->get_index()] == from_p && !locked[u->get_index()]) {
                            update_bucket(u->get_index(), gains[u->get_index()], gains[u->get_index()] + 1);
                        }
                    }
                }
            }
        }
        
        // Rollback moves after best_step
        if(max_prefix_gain > 0) {
            improvement = true;
            for(int i = move_history.size() - 1; i > best_step; i--) {
                int node_id = move_history[i];
                if(local_part[node_id] == 0) { local_part[node_id] = 1; size0--; size1++; }
                else { local_part[node_id] = 0; size1--; size0++; }
            }
        } else {
            // Revert all moves if no prefix improves cut
            for(int i = move_history.size() - 1; i >= 0; i--) {
                int node_id = move_history[i];
                if(local_part[node_id] == 0) { local_part[node_id] = 1; size0--; size1++; }
                else { local_part[node_id] = 0; size1--; size0++; }
            }
        }
    } // End of single FM pass

    // Calculate current cut size for this restart
    int current_cut = 0;
    for(auto net : graph.get_nets()) {
        bool in_0 = false, in_1 = false;
        for(auto node : net->get_nodes()) {
            if(local_part[node->get_index()] == 0) in_0 = true;
            else in_1 = true;
            if(in_0 && in_1) {
                current_cut++;
                break;
            }
        }
    }
    
    #pragma omp critical
    {
        if (current_cut < best_global_cut) {
            best_global_cut = current_cut;
            best_global_part = local_part;
        }
    }
    
    } // End of random restarts
    
    part = best_global_part;
}

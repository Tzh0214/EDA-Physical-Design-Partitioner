#include "Graph.h"
#include <fstream>
#include <sstream>
#include <iostream>

bool Graph::read_hgr(const std::string& filename) {
    std::ifstream fin(filename);
    if (!fin) {
        std::cerr << "[Error] Cannot open " << filename << "\n";
        return false;
    }

    std::string line;
    while (std::getline(fin, line)) {
        if (line.empty() || line[0] == '%') continue;
        std::stringstream ss(line);
        ss >> num_nets >> num_nodes;
        break;
    }

    nodes.resize(num_nodes + 1);
    nets.resize(num_nets + 1);
    for (int i = 1; i <= num_nodes; ++i) {
        nodes[i].id = i;
    }

    for (int i = 1; i <= num_nets; ++i) {
        std::getline(fin, line);
        std::stringstream ss(line);
        int u;
        nets[i].id = i;
        while (ss >> u) {
            nets[i].nodes.push_back(u);
            nodes[u].nets.push_back(i);
        }
    }
    return true;
}

bool Graph::read_case(const std::string& filename) {
    std::ifstream fin(filename);
    if (!fin) {
        std::cerr << "[Error] Cannot open " << filename << "\n";
        return false;
    }

    if (!(fin >> num_nodes >> num_nets)) {
        return false;
    }

    nodes.resize(num_nodes + 1);
    nets.resize(num_nets + 1);
    for (int i = 1; i <= num_nodes; ++i) {
        nodes[i].id = i;
    }

    std::string line;
    std::getline(fin, line);

    for (int i = 1; i <= num_nets; ++i) {
        nets[i].id = i;
        if (!std::getline(fin, line)) return false;
        if (line.empty()) {
            --i;
            continue;
        }

        std::stringstream ss(line);
        int u = 0;
        while (ss >> u) {
            u++;
            if (u >= 1 && u <= num_nodes) {
                nets[i].nodes.push_back(u);
                nodes[u].nets.push_back(i);
            }
        }
    }

    int partition_target = 0;
    while (std::getline(fin, line)) {
        if (line.empty()) continue;
        std::stringstream ss(line);
        int u;
        while (ss >> u) {
            u++;
            if (u >= 1 && u <= num_nodes) {
                nodes[u].is_fixed = true;
                nodes[u].fixed_partition = partition_target;
            }
        }
        partition_target++;
    }
    return true;
}

bool Graph::read_topo(const std::string& topo_filename) {
    std::ifstream fin(topo_filename);
    if (!fin) return false;

    int num_fpgas, num_conns;
    fin >> num_fpgas >> num_conns;
    topo_dist.assign(num_fpgas, std::vector<int>(num_fpgas, 1000000000));
    for (int i = 0; i < num_fpgas; ++i) topo_dist[i][i] = 0;

    for (int i = 0; i < num_conns; ++i) {
        int u, v;
        if (fin >> u >> v) {
            topo_dist[u][v] = 1;
            topo_dist[v][u] = 1;
        }
    }

    for (int k = 0; k < num_fpgas; ++k) {
        for (int i = 0; i < num_fpgas; ++i) {
            for (int j = 0; j < num_fpgas; ++j) {
                if (topo_dist[i][k] < 1000000000 && topo_dist[k][j] < 1000000000) {
                    int through_k = topo_dist[i][k] + topo_dist[k][j];
                    if (topo_dist[i][j] > through_k) topo_dist[i][j] = through_k;
                }
            }
        }
    }
    return true;
}

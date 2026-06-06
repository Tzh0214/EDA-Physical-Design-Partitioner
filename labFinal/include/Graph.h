#pragma once
#include <vector>
#include <string>

struct Node {
    int id;
    std::vector<int> nets;
    int partition = -1;
    bool is_fixed = false;
    int fixed_partition = -1;
};

struct Net {
    int id;
    std::vector<int> nodes;
};

class Graph {
public:
    int num_nodes = 0;
    int num_nets = 0;
    std::vector<Node> nodes;
    std::vector<Net> nets;

    bool read_hgr(const std::string& filename);
    bool read_case(const std::string& filename);
    bool read_topo(const std::string& topo_filename);
    std::vector<std::vector<int>> topo_dist;
};

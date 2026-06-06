#include <fstream>
#include <iostream>
#include <sstream>
#include <vector>
#include <string>
#include <set>
#include "Net.h"
#include "Node.h"
#include "Graph.h"
#include "evaluate.h"
#include "solution.h"

using namespace std;

int main(int argc, char **argv) {
    if(argc < 2) {
        cout << "Usage: ./main benchmark_file" << endl;
        exit(-1);
    }
    string benchmark_name = argv[1];

    Solution solution;
    Graph graph;

    solution.read_benchmark(graph, benchmark_name);    

    cout << "Num nodes: " << graph.get_node_num() << endl;
    cout << "Num nets: " << graph.get_net_num() << endl;

    // 1. finish your partition algorithm
    vector<int> part;
    solution.my_partition_algorithm(graph, part);

    // 2. output your partition result to a file
#ifdef _WIN32
    system("mkdir results >nul 2>&1");
#else
    system("mkdir -p results >/dev/null 2>&1");
#endif

    string out_file = benchmark_name;
    size_t pos = out_file.find_last_of("/\\");
    if(pos != string::npos) {
        out_file = out_file.substr(pos + 1);
    }
    out_file = out_file.substr(0, out_file.find_last_of('.'));
    out_file = "results/" + out_file + "_partition.txt";
    
    ofstream fout(out_file);
    for (int i = 1; i <= graph.get_node_num(); i++) {
        fout << part[i] << "\n";
    }
    fout.close();

    // 3. evaluate your partition result
    cout << "Cut size: " << evaluate(graph, out_file) << endl;

    return 0;
}

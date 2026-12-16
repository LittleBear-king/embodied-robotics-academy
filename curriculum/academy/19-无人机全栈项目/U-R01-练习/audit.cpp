#include <fstream>
#include <iostream>
#include <string>
#include <vector>
struct Note {std::string a,v,t,s,sign; int n;};
int main() {
    std::ifstream source("evidence.tsv");
    if (!source) return 1;
    std::vector<Note> rows;
    Note row;
    while (source >> row.a >> row.v >> row.t >> row.n >> row.s >> row.sign)
        rows.push_back(row);
    std::string a,v,t,s;
    int cut;
    const char* states[] = {"MISSING","READY","BLOCK","CONFLICT"};
    while (std::cin >> a >> v >> t >> cut >> s) {
        unsigned mask = 0;
        for (const auto& e : rows) {
            if (e.s != s || e.n > cut) continue;
            if (e.a == a && e.v == v && e.t == t)
                mask |= e.sign == "YES" ? 1U : 2U;
        }
        std::cout << s << ' ' << states[mask] << '\n';
    }
}

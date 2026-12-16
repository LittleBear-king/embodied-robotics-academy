#include <iomanip>
#include <iostream>
#include <string_view>
#include <utility>
#include <vector>

using Cue = std::pair<std::string_view,std::string_view>;
using Row = std::vector<Cue>;
std::string_view verdict(const Row& cues) {
    if (cues.size() < 2) return "COUNT";
    bool collision = false;
    for (std::size_t i = 0; i < cues.size(); ++i) {
        if (cues[i].first.empty() && cues[i].second.empty()) return "EMPTY";
        for (std::size_t j = 0; j < i; ++j)
            if (cues[i] == cues[j]) collision = true;
    }
    return collision ? "COLLISION" : "UNIQUE";
}
int main() {
    std::pair<Row,std::string_view> cases[]{
        {{{"A","C"},{"B","C"}},"UNIQUE"},
        {{{"A","C"},{"A","C"}},"COLLISION"},
        {{{"A","C"},{"A","T"}},"UNIQUE"},
        {{{"A",""},{"B",""}},"UNIQUE"},
        {{{"","C"},{"","T"}},"UNIQUE"},
        {{{"",""},{"A","C"}},"EMPTY"},
        {{{"A","C"},{"A","C"},{"",""}},"EMPTY"},
        {{{"A","C"}},"COUNT"},
        {{{"A","C"},{"B","T"},{"A","C"}},"COLLISION"}
    };
    int i = 0;
    for (const auto& [cues,want] : cases) {
        auto got = verdict(cues);
        if (got != want) return 1;
        std::cout << std::setw(2) << std::setfill('0') << ++i << " " << got << '\n';
    }
}

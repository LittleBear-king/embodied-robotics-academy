#include <algorithm>
#include <array>
#include <iomanip>
#include <iostream>
#include <string_view>
#include <vector>
using namespace std::literals;
using Word = std::string_view;
using Row = std::vector<Word>;
const std::array order{"SUN"sv,"INK"sv,"LEAF"sv,"MOON"sv};

Word classify(const Row& row) {
    if (row.size() != order.size()) return "COUNT";
    unsigned seen = 0;
    bool repeated = false;
    bool forward = true, backward = true;
    for (std::size_t i = 0; i < row.size(); ++i) {
        auto pos = std::find(order.begin(), order.end(), row[i]);
        if (pos == order.end()) return "UNKNOWN";
        auto bit = 1u << (pos - order.begin());
        repeated = repeated || (seen & bit);
        seen |= bit;
        forward = forward && row[i] == order[i];
        backward = backward && row[i] == order[order.size()-1-i];
    }
    if (repeated) return "DUP";
    if (forward) return "OK";
    return backward ? "REVERSE" : "PERMUTE";
}

int main() {
    std::pair<Row, Word> cases[]{
        {{"SUN","INK","LEAF","MOON"}, "OK"},
        {{"MOON","LEAF","INK","SUN"}, "REVERSE"},
        {{"SUN","LEAF","INK","MOON"}, "PERMUTE"},
        {{"SUN","INK","INK","MOON"}, "DUP"},
        {{"SUN","INK","DUST","MOON"}, "UNKNOWN"},
        {{"SUN","INK","MOON"}, "COUNT"},
        {{"SUN","INK","LEAF","MOON","SUN"}, "COUNT"},
        {{"INK","LEAF","MOON","SUN"}, "PERMUTE"},
        {{"SUN","SUN","DUST","MOON"}, "UNKNOWN"}
    };
    int n = 0;
    for (const auto& [row, want] : cases) {
        auto got = classify(row);
        if (got != want) return 1;
        std::cout << std::setw(2) << std::setfill('0') << ++n << " " << got << '\n';
    }
}

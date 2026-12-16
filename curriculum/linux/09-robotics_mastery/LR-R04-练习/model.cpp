#include <iomanip>
#include <iostream>
#include <string>
#include <string_view>
using W = std::string_view;
struct Entry { W place, alias, key; };
constexpr Entry rows[]{
    {"A","LOW","X1"},{"A","LOW","X1"},{"A","BASE","X1"},
    {"B","LOW","Y1"},{"A","TOP","X2"},{"B","TOP","Y2"},
    {"A","HALL","X2"},{"A","HALL","X3"}
};

std::string classify(W place, W alias) {
    bool known = place.empty(), many = false;
    W first;
    for (const auto& r : rows) {
        if (place == r.place) known = true;
        if ((!place.empty() && place != r.place) || alias != r.alias) continue;
        if (first.empty()) first = r.key;
        else if (first != r.key) many = true;
    }
    if (!known) return "SCOPE";
    if (many) return "AMBIG";
    if (first.empty()) return "NONE";
    return "ONE:"+std::string(first);
}
int main() {
    struct Case { W place, alias, want; };
    Case cases[]{
        {"A","LOW","ONE:X1"},{"B","LOW","ONE:Y1"},
        {"","LOW","AMBIG"},{"A","BASE","ONE:X1"},
        {"","BASE","ONE:X1"},{"A","HALL","AMBIG"},
        {"B","BASE","NONE"},{"C","LOW","SCOPE"},
        {"A","base","NONE"},{"","Z","NONE"}
    };
    int i = 0;
    for (auto c : cases) {
        auto got = classify(c.place,c.alias);
        if (got != c.want) return 1;
        std::cout << std::setw(2) << std::setfill('0') << ++i << " " << got << '\n';
    }
}

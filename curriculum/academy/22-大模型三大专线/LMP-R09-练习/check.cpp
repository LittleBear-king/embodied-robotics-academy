#include <algorithm>
#include <array>
#include <iostream>
#include <vector>

using Row = std::array<int, 4>;
using Rows = std::vector<Row>;
constexpr int dead = 1000;

bool mixed(const Rows& rows) {
    for (const auto& r : rows) if (r[3] != rows.front()[3]) return true;
    return false;
}

int fixed(const Rows& rows) {
    int best = dead;
    for (int mask = 0; mask < 8; ++mask) {
        int cost = 0;
        for (int j = 0; j < 3; ++j) cost += (mask >> j) & 1;
        bool valid = true;
        for (const auto& a : rows) for (const auto& b : rows) {
            if (a[3] == b[3]) continue;
            bool separated = false;
            for (int j = 0; j < 3; ++j)
                if ((mask & (1 << j)) && a[j] != b[j]) separated = true;
            if (!separated) valid = false;
        }
        if (valid) best = std::min(best, cost);
    }
    return best;
}

bool can(const Rows& rows, int mask, const std::array<int,3>& cost, int budget) {
    if (!mixed(rows)) return true;
    for (int j = 0; j < 3; ++j) {
        if (!(mask & (1 << j)) || budget < cost[j]) continue;
        Rows left, right;
        for (const auto& r : rows) (r[j] ? right : left).push_back(r);
        if (left.empty() || right.empty()) continue;
        int remain = mask & ~(1 << j);
        if (can(left, remain, cost, budget - cost[j]) &&
            can(right, remain, cost, budget - cost[j])) return true;
    }
    return false;
}

int minimum(const Rows& rows, int mask, const std::array<int,3>& cost) {
    for (int b = 0; b <= cost[0] + cost[1] + cost[2]; ++b)
        if (can(rows, mask, cost, b)) return b;
    return dead;
}

void show(const char* name, int result) {
    std::cout << name << '=';
    if (result == dead) std::cout << '-'; else std::cout << result;
    std::cout << '\n';
}

int main() {
    const Rows r{{0,0,0,0},{0,1,0,1},{1,0,0,2},{1,0,1,3}};
    const std::array<int,3> unit{1,1,1};
    show("fixed", fixed(r));
    show("adaptive", minimum(r,7,unit));
    show("weighted", minimum(r,7,{2,1,3}));
    show("missing_branch", minimum(r,3,unit));
    Rows aug = r;
    aug.push_back({0,0,0,3});
    show("conflicting_clone", minimum(aug,7,unit));
    aug.back() = r.front();
    show("same_verdict_clone", minimum(aug,7,unit));
}

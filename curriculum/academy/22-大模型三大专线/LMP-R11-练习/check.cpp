#include <algorithm>
#include <array>
#include <iostream>
#include <vector>

using Cover = std::array<bool,9>;

Cover row(std::initializer_list<int> ids) {
    Cover out{};
    for (int j : ids) out[j] = true;
    return out;
}

int minimum(const std::vector<Cover>& rows, int fields) {
    const int huge = 1000;
    const unsigned states = 1u << fields;
    std::vector<int> best(states, huge);
    best[0] = 0;
    for (const auto& r : rows) {
        unsigned bits = 0;
        for (int j = 0; j < fields; ++j)
            if (r[j]) bits |= 1u << j;
        auto next = best;
        for (unsigned s = 0; s < states; ++s)
            next[s | bits] = std::min(next[s | bits], best[s] + 1);
        best.swap(next);
    }
    return best.back() == huge ? -1 : best.back();
}

int greedy(const std::vector<Cover>& rows) {
    Cover seen{};
    int remaining = 8, k = 0;
    while (remaining) {
        int best = 0;
        const Cover* chosen = nullptr;
        for (const auto& r : rows) {
            int gain = 0;
            for (int j = 0; j < 8; ++j) if (r[j] && !seen[j]) ++gain;
            if (gain > best) { best = gain; chosen = &r; }
        }
        if (!chosen) return -1;
        for (int j = 0; j < 8; ++j) if ((*chosen)[j]) seen[j] = true;
        remaining -= best;
        ++k;
    }
    return k;
}

void show(const char* title, int n) {
    std::cout << title << '=';
    if (n < 0) std::cout << '-'; else std::cout << n;
    std::cout << '\n';
}

int main() {
    const std::vector<Cover> pairs{row({0,4}),row({1,5}),row({2,6}),row({3,7})};
    std::vector<Cover> rows{row({0,1,2,4,5}),row({0,1,2,3}),row({4,5,6,7})};
    rows.insert(rows.end(), pairs.begin(), pairs.end());
    show("minimum", minimum(rows,8));
    show("greedy", greedy(rows));
    show("irredundant", minimum(pairs,8));
    bool every_deletion_loses = true;
    for (std::size_t j = 0; j < pairs.size(); ++j) {
        auto reduced = pairs;
        reduced.erase(reduced.begin() + j);
        if (minimum(reduced,8) != -1) every_deletion_loses = false;
    }
    std::cout << "subset_deletion_loses=" << (every_deletion_loses ? "yes" : "no") << '\n';
    auto reduced = rows;
    reduced.pop_back();
    show("full_minus_pair_still", minimum(reduced,8));
    rows.push_back(rows.front());
    show("duplicate_no_improvement", minimum(rows,8));
    show("zero_column", minimum(rows,9));
}

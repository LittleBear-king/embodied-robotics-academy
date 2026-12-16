#include <cstddef>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

using Contents = std::vector<std::pair<int,char>>;

bool local_ok(const Contents& data, const Contents& manifest) {
    if (data.size() != manifest.size()) return false;
    for (std::size_t i = 0; i < data.size(); ++i) {
        for (std::size_t j = 0; j < i; ++j)
            if (data[i].first == data[j].first) return false;
        int match = 0;
        for (const auto& m : manifest)
            if (m == data[i]) ++match;
        if (match != 1) return false;
    }
    return true;
}

bool all_slots_match(const Contents& data, const Contents& anchor) {
    if (data.size() != anchor.size()) return false;
    for (std::size_t pos = 0; pos < anchor.size(); ++pos)
        if (data[pos].first != anchor[pos].first || data[pos].second != anchor[pos].second)
            return false;
    return true;
}

void show(const std::string& name, const Contents& data, const Contents& manifest,
          const Contents* anchor, bool scope_good = true) {
    std::cout << name << '=' << (local_ok(data, manifest) ? "yes" : "no") << '/';
    if (!anchor || !scope_good) std::cout << "unknown";
    else std::cout << (all_slots_match(data, *anchor) ? "yes" : "no");
    std::cout << '\n';
}

int main() {
    const Contents base{{10,'a'},{20,'b'}}, changed{{10,'c'},{20,'b'}},
                   one{{10,'a'}}, reverse{{20,'b'},{10,'a'}},
                   duplicate{{10,'a'},{20,'b'},{10,'a'}};
    show("valid", base, base, &base);
    show("no_anchor", base, base, nullptr);
    show("wrong_scope", base, base, &base, false);
    show("content_drift", changed, base, &base);
    show("local_agree", changed, changed, &base);
    show("order_drift", reverse, base, &base);
    show("missing_slot", one, one, &base);
    show("duplicate_slot", duplicate, base, &base);
}

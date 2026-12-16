#include <iostream>
#include <sstream>
#include <string>
#include <set>
#include <vector>
struct Block {std::string id, owner, rev;};
const char* inspect(const std::string& role, const std::string& panel,
                    const std::string& rev, const std::string& link,
                    const std::string& brief, const std::vector<Block>& blocks) {
    if (role == "decor") {
        if (link != "-" || brief != "empty" || !blocks.empty()) return "DECORATIVE_CONTRACT";
        return "OK";
    }
    if (brief != "brief") return "SHORT_REQUIRED";
    std::set<std::string> ids;
    const Block* selected = nullptr;
    for (const auto& b : blocks) {
        if (!ids.insert(b.id).second) return "DUPLICATE";
        if (b.id == link) selected = &b;
    }
    if (!selected) return "UNBOUND";
    if (selected->owner != panel) return "WRONG_OWNER";
    if (selected->rev != rev) return "STALE";
    if (blocks.size() > 1) return "ORPHAN";
    return "OK";
}
int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream in(line);
        std::string name, role, panel, rev, link, brief, raw;
        if (!(in >> name >> role >> panel >> rev >> link >> brief)) return 1;
        std::vector<Block> blocks;
        while (in >> raw) {
            std::istringstream entry(raw);
            Block b;
            if (!std::getline(entry,b.id,':') || !std::getline(entry,b.owner,':') ||
                !std::getline(entry,b.rev,':') || b.rev.find(':') != std::string::npos) return 1;
            blocks.push_back(b);
        }
        std::cout << name << ' ' << inspect(role,panel,rev,link,brief,blocks) << '\n';
    }
}

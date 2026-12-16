#include <iomanip>
#include <iostream>
#include <string_view>
struct Row { char card, rev, key; int x,y,w,h; std::string_view want; };
std::string_view check(Row r) {
    if (r.card != r.rev) return "REV";
    if (r.key != 'W' && r.key != 'D') return "KEY";
    if (r.x < 0 || r.y < 0 || r.x > 12 || r.y > 8 || r.w <= 0 || r.h <= 0)
        return "BOX";
    return r.w > 12-r.x || r.h > 8-r.y ? "BOX" : "PASS";
}
int main() {
    Row rows[] = {
        {'B','B','D',2,3,4,2,"PASS"},
        {'A','B','D',2,3,4,2,"REV"},
        {'B','B','P',2,3,4,2,"KEY"},
        {'B','B','D',2,3,0,2,"BOX"},
        {'B','B','W',11,7,1,1,"PASS"},
        {'B','B','W',11,7,2,1,"BOX"},
        {'B','B','D',1,8,1,1,"BOX"},
        {'A','B','P',1,8,1,1,"REV"}
    };
    int i = 0;
    for (auto r : rows) {
        auto got = check(r);
        if (got != r.want) return 1;
        std::cout << std::setw(2) << std::setfill('0') << ++i << " " << got << '\n';
    }
}

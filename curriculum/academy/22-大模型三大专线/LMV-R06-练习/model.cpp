#include <iomanip>
#include <iostream>
#include <string>
#include <string_view>
using W = std::string_view;
struct Row { char p, v, id; W key; char type; };
constexpr Row rows[]{
    {'P','A','K',"old",'S'},{'P','B','K',"new",'L'},
    {'P','B','T',"t",'C'},{'P','B','D',"d",'L'},{'P','B','D',"other",'L'},
    {'Q','B','K',"outside",'L'}
};
std::string check(char p, char v, char id, char type) {
    bool found_package = false, found_version = false;
    const Row* one = nullptr;
    for (const auto& r : rows) {
        if (r.p != p) continue;
        found_package = true;
        if (r.v != v) continue;
        found_version = true;
        if (r.id != id) continue;
        if (one) return "DUP";
        one = &r;
    }
    if (!found_package) return "PACKAGE";
    if (!found_version) return "REV";
    if (!one) return "MISSING";
    if (one->type != type) return "TYPE";
    return "OK:"+std::string(one->key);
}
int main() {
    struct Case { char p,v,id,t; W expected; };
    Case cases[]{
        {'P','B','K','L',"OK:new"},{'P','A','K','L',"TYPE"},
        {'P','A','K','S',"OK:old"},{'P','C','K','L',"REV"},
        {'R','B','K','L',"PACKAGE"},{'P','B','Z','L',"MISSING"},
        {'P','B','D','L',"DUP"},{'P','B','T','C',"OK:t"},
        {'Q','B','K','L',"OK:outside"},{'P','B','D','S',"DUP"},
        {'P','A','T','C',"MISSING"}
    };
    int i = 0;
    for (const auto& c : cases) {
        auto got = check(c.p,c.v,c.id,c.t);
        if (got != c.expected) return 1;
        std::cout << std::setw(2) << std::setfill('0') << ++i << " " << got << '\n';
    }
}

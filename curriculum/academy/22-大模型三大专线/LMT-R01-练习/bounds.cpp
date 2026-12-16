#include <iostream>
#include <set>
#include <stdexcept>
#include <utility>
#include <vector>

struct Row { int a,b,y; };
using Rows = std::vector<Row>;
void check(bool ok) {
    if (!ok) throw std::runtime_error("fixture failed");
}
void visit(const Rows& rs, std::size_t i, int a, int b, std::set<int>& out) {
    if (i == rs.size()) {
        out.insert(a-b);
        return;
    }
    const auto r=rs[i];
    for (int y : {0,1})
        if (r.y == -1 || r.y == y)
            visit(rs,i+1,a+(r.a==y),b+(r.b==y),out);
}
std::set<int> exact(const Rows& rs) {
    if (rs.empty()) throw std::invalid_argument("empty roster");
    std::set<int> out;
    visit(rs,0,0,0,out);
    return out;
}
void fixture(const char* name, Rows rs, const std::set<int>& expected) {
    auto got=exact(rs);
    check(got==expected);
    for (auto& r:rs) std::swap(r.a,r.b);
    std::set<int> reversed;
    for (int d:got) reversed.insert(-d);
    check(exact(rs)==reversed);
    std::cout << name << " N=" << rs.size() << " possible=";
    const char* sep="";
    for (int d:got) {
        std::cout << sep << d;
        sep=",";
    }
    std::cout << '\n';
}
int main() {
    const Rows sheet{{1,0,1},{0,0,0},{0,1,0},{1,0,-1},{1,1,-1},{0,0,-1},{0,0,1}};
    fixture("worksheet",sheet,{1,3});
    fixture("agreement",{{1,1,-1},{0,0,-1}},{0});
    fixture("one_unknown",{{1,0,-1}},{-1,1});
    auto resolved=sheet;
    resolved[3].y=0;
    fixture("resolved",resolved,{1});
    int a=0,b=0,known=0;
    for (auto r:sheet) if (r.y>=0) {
        ++known;
        a+=r.a==r.y;
        b+=r.b==r.y;
    }
    int n=static_cast<int>(sheet.size());
    auto all=exact(sheet);
    check(a-b-(n-known)<*all.begin());
    check((a-b)*n>*all.rbegin()*known);
    check(exact({{1,0,0}})!=exact({{1,0,-1}}));
    bool empty_rejected=false;
    try { exact({}); } catch (const std::invalid_argument&) { empty_rejected=true; }
    check(empty_rejected);
    std::cout << "negative_controls=independent,filtered,default_zero,empty\n";
}

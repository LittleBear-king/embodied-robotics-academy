#include <array>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <set>
#include <algorithm>
using Row = std::array<int,4>;
using World = std::vector<std::set<int>>;
std::set<int> options(Row r) {
    if(r[0]>r[1] || r[2]>r[3]) throw std::invalid_argument("row");
    std::set<int> values;
    for(int s=r[0]; s<=r[1]; ++s)
        for(int e=r[2]; e<=r[3]; ++e)
            if(e>=s) values.insert(e-s);
    if(values.empty()) throw std::invalid_argument("causal");
    return values;
}
void enumerate(const World& values, std::vector<int>& chosen, World& result) {
    if(chosen.size()==values.size()) {
        auto ranked=chosen;
        std::sort(ranked.begin(),ranked.end());
        for(std::size_t i=0;i<ranked.size();++i) result[i].insert(ranked[i]);
        return;
    }
    for(int d: values[chosen.size()]) {
        chosen.push_back(d);
        enumerate(values,chosen,result);
        chosen.pop_back();
    }
}
const std::set<int>& rank(const World& w, std::size_t k) {
    if(k==0||k>w.size()) throw std::invalid_argument("rank");
    return w[k-1];
}
void check(bool ok) { if(!ok) std::exit(1); }
template<typename F> void reject(F fn) {
    try { fn(); } catch(const std::invalid_argument&) { return; }
    std::exit(2);
}
int main() {
    const std::array<Row,5> rows{{
        {1,3,8,11},{21,22,32,35},{40,44,48,51},{60,62,61,65},{80,81,100,104}
    }};
    World options_by_row;
    for(auto r: rows) options_by_row.push_back(options(r));
    World result(rows.size());
    std::vector<int> chosen;
    enumerate(options_by_row,chosen,result);
    for(std::size_t k=1;k<=rows.size();++k) {
        const auto& s=rank(result,k);
        const int lo=*s.begin(),hi=*s.rbegin();
        check(static_cast<int>(s.size())==hi-lo+1);
        std::cout<<k<<" "<<lo<<" "<<hi<<"\n";
    }
    check(rank(result,4)==std::set<int>({10,11,12,13,14}));
    check(options({1,4,2,5})==std::set<int>({0,1,2,3,4}));
    reject([]{ options({3,2,4,6}); });
    reject([]{ options({8,9,1,7}); });
    reject([&]{ rank(result,0); });
    reject([]{ rank({},1); });
    for(int t: {9,10,14}) {
        bool some_pass=false,some_fail=false;
        for(int d: rank(result,4)) (d<=t ? some_pass : some_fail)=true;
        std::cout<<t<<" "<<(!some_fail ? "pass" : !some_pass ? "fail" : "undetermined")<<"\n";
    }
    std::cout<<"witness-and-negative-checks ok\n";
}

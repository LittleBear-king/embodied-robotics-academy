#include <algorithm>
#include <array>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
struct Plan{std::string p;std::vector<int> s;};
struct Row{std::string p;int i,a,b;};
std::string audit(const std::vector<Plan>& plans, const std::vector<Row>& rows) {
    for (std::size_t k=0;k<plans.size();++k) {
        const auto& t=plans[k];
        if(t.p.empty()||t.s.size()<2||t.s[0]!=0) return "plan";
        if(std::adjacent_find(t.s.begin(),t.s.end(),[](int a,int b){return a>=b;})!=t.s.end()) return "plan";
        for(std::size_t j=0;j<k;++j) if(plans[j].p==t.p) return "plan";
    }
    for(std::size_t k=0;k<rows.size();++k){
        const auto& r=rows[k];
        auto p=std::find_if(plans.begin(),plans.end(),[&](const Plan& t){return r.p==t.p;});
        if(p==plans.end()) return "foreign";
        if(r.i<0||static_cast<std::size_t>(r.i)>=p->s.size()-1||p->s[r.i]!=r.a||p->s[1+static_cast<std::size_t>(r.i)]!=r.b) return "window";
        for(std::size_t j=0;j<k;++j) if(rows[j].p==r.p&&rows[j].i==r.i) return "duplicate";
    }
    for(const auto& p:plans) for(std::size_t i=0;i+1<p.s.size();++i){
        if(std::none_of(rows.begin(),rows.end(),[&](const Row& r){return p.p==r.p&&static_cast<std::size_t>(r.i)==i;})) return "missing";
    }
    return "ok";
}
int main(){
    const std::vector<Plan> p{{"A",{0,2,5}},{"B",{0,3}}};
    const Row a{"A",0,0,2},b{"A",1,2,5},c{"B",0,0,3};
    auto check=[](const std::string& a,const std::string& b){if(a!=b)throw std::runtime_error(b);};
    check(audit(p,{a,b,c}),"ok");
    check(audit(p,{a,a,c}),"duplicate");
    check(audit(p,{a,c}),"missing");
    check(audit(p,{a,b,{"X",0,0,3}}),"foreign");
    check(audit(p,{a,{"A",1,1,4},c}),"window");
    check(audit({{"A",{0,2,2}}},{}),"plan");
    std::array<Row,3> cases{a,b,c};
    std::array<int,3> order{0,1,2};
    do{check(audit(p,{cases[order[0]],cases[order[1]],cases[order[2]]}),"ok");}
    while(std::next_permutation(order.begin(),order.end()));
    std::cout<<"ok=1 rejected=5 permutations=6\n";
}

#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
struct Group{std::string key;int amount;std::string unit;int slots;};
using Report=std::tuple<long long,long long,std::string,bool>;
Report assess(const std::vector<Group>& groups,int bound){
    if(bound<0 || groups.empty() || groups.size()>32)throw std::invalid_argument("batch");
    long long cost=0,slots=0;
    for(std::size_t i=0;i<groups.size();++i){
        const auto& g=groups[i];
        if(g.key.empty()||g.amount<0||g.slots<=0)throw std::invalid_argument("group");
        for(std::size_t j=0;j<i;++j)if(groups[j].key==g.key)throw std::invalid_argument("identity");
        if(g.unit=="tick")cost+=g.amount;
        else if(g.unit=="pack")cost+=4LL*g.amount;
        else throw std::invalid_argument("unit");
        slots+=g.slots;
    }
    // Compare without multiplying bound by slots; safe in this finite fixture domain.
    const auto q=cost/slots,r=cost%slots;
    const auto g=std::gcd(cost,slots);
    return {cost,slots,std::to_string(cost/g)+"/"+std::to_string(slots/g),q<bound||(q==bound&&r==0)};
}
int main(){
    const Group a{"A",3,"pack",8},b{"B",2,"tick",2};
    const Report correct{14,10,"7/5",false};
    if(assess({a,b},1)!=correct||!std::get<3>(assess({a,b},2))||!std::get<3>(assess({{"A",1,"pack",4}},1)))throw std::logic_error("known");
    if(assess({b,{"Ax",1,"pack",3},{"Ay",2,"pack",5}},1)!=correct)throw std::logic_error("refine");
    const std::vector<std::pair<std::vector<Group>,int>> bads{
        {{},1},{{a,a},1},{{{"A",3,"box",8}},1},{{{"A",3,"pack",0}},1},{{{"A",-1,"pack",8}},1},{{a},-1}};
    for(const auto& [rows,lim]:bads){
        try{assess(rows,lim);}catch(const std::invalid_argument&){continue;}
        throw std::logic_error("invalid accepted");
    }
    std::cout<<"cost=14 slots=10 ratio=7/5 limit1=fail limit2=pass equality=pass refinement=pass rejected=6\n";
}

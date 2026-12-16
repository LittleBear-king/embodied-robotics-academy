#include <array>
#include <cstdlib>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

using Cells=std::vector<std::pair<std::string,int>>;
using Table=std::array<std::array<int,3>,3>;
struct Stats {std::string exact;std::string kappa;Table m;};
std::string rat(long long x,long long y){
    auto g=std::gcd(x,y);
    return "\"" + std::to_string(x/g) + (y/g==1 ? "" : "/"+std::to_string(y/g)) + "\"";
}
Stats evaluate(const Cells& a,const Cells& b){
    if(a.empty()||a.size()!=b.size()) throw std::invalid_argument("pair");
    Table m{};
    std::set<std::string> seen;
    std::map<std::string,int> lookup;
    for(const auto& [id,y]:b)
        if(id.empty()||y<0||y>2||!lookup.emplace(id,y).second) throw std::invalid_argument("B");
    for(const auto& [id,x]:a){
        auto p=lookup.find(id);
        if(x<0||x>2||p==lookup.end()||!seen.insert(id).second) throw std::invalid_argument("A");
        ++m[x][p->second];
    }
    // Direct Cartesian product computes the independent marginal witness without transposing the contingency table.
    long long observed=0,expected=0,diagonal=0;
    for(const auto& [id,x]:a){
        observed+=std::abs(x-lookup.at(id));
        diagonal+=x==lookup.at(id);
        for(const auto& item:b) expected+=std::abs(x-item.second);
    }
    const long long n=a.size();
    return {rat(diagonal,n),expected ? rat(expected-n*observed,expected) : "null",m};
}
Cells rows(std::initializer_list<int> xs){
    Cells out;
    size_t k=0;
    for(int x:xs)out.emplace_back(std::to_string(k++),x);
    return out;
}
Cells triple(int n){ return rows({n%3,(n/3)%3,n/9}); }
int main(){
    const std::map<std::string,std::pair<Cells,Cells>> samples{
        {"constant",{rows({2,2,2}),rows({2,2,2})}},
        {"mixed",{rows({0,0,1,1,2,2}),rows({0,1,1,2,2,2})}},
        {"prevalent",{rows({2,2,2,2,2,2}),rows({0,2,2,2,2,0})}},
        {"reversed",{rows({0,0,2,2}),rows({2,2,0,0})}},
    };
    int pairs=0;
    for(int i=0;i<27;++i)for(int j=0;j<27;++j){
        const auto a=evaluate(triple(i),triple(j)),b=evaluate(triple(j),triple(i));
        if(a.exact!=b.exact||a.kappa!=b.kappa)throw std::logic_error("not symmetric");
        ++pairs;
    }
    const std::vector<std::pair<Cells,Cells>> bads{
       {rows({0}),rows({3})},{{},{}},{{{"0",0},{"0",1}},rows({0,1})},{{{"z",1}},rows({1})}
    };
    int invalid=0;
    for(const auto& [a,b]:bads){
        try { evaluate(a,b); } catch(const std::invalid_argument&) {++invalid;}
    }
    if(invalid!=4)throw std::logic_error("invalid accepted");
    std::cout<<"{\"cases\": {";
    size_t k=0;
    for(const auto& [label,ab]:samples){
        auto a=evaluate(ab.first,ab.second);
        if(k++)std::cout<<", ";
        std::cout<<"\""<<label<<"\": {\"agreement\": "<<a.exact<<", \"kappa\": "<<a.kappa<<", \"table\": [";
        for(int i=0;i<3;++i){
            if(i) std::cout<<", ";
            std::cout<<"["<<a.m[i][0]<<", "<<a.m[i][1]<<", "<<a.m[i][2]<<"]";
        }
        std::cout<<"]}";
    }
    std::cout<<"}, \"invalid\": "<<invalid<<", \"pairs\": "<<pairs<<"}\n";
}

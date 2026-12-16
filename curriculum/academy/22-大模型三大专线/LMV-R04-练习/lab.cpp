#include <algorithm>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using Text=std::string;
using Edges=std::vector<std::pair<char,char>>;
using Answer=std::pair<Text,Text>;
Answer solve(Text ids,const Edges& edges){
    std::sort(ids.begin(),ids.end());
    if(std::adjacent_find(ids.begin(),ids.end())!=ids.end()) throw std::invalid_argument("duplicate nodes");
    std::set<std::pair<char,char>> unique;
    for(auto edge:edges){
        if(ids.find(edge.first)==Text::npos||ids.find(edge.second)==Text::npos||!unique.insert(edge).second)
            throw std::invalid_argument("edge");
    }
    // Independent exhaustive oracle; fixtures have at most six vertices.
    if(ids.size()>8) throw std::invalid_argument("exhaustive teaching limit");
    size_t valid=0;
    Text first;
    do{
        bool ok=true;
        for(auto [a,b]:edges) if(ids.find(a)>=ids.find(b)){ok=false;break;}
        if(ok){if(valid==0) first=ids; ++valid;}
    }while(std::next_permutation(ids.begin(),ids.end()));
    if(!valid) return {"cycle",""};
    return {valid==1?"unique":"multiple",first};
}
struct Case{Text nodes;Edges edges;Answer expected;};
int main(){
    for(const auto& test:std::vector<Case>{
        {"ABCD",{{'A','B'},{'B','C'},{'C','D'}},{"unique","ABCD"}},
        {"CBDA",{{'A','B'},{'A','C'},{'B','D'},{'C','D'}},{"multiple","ABCD"}},
        {"ABCD",{{'A','B'},{'C','D'},{'D','C'}},{"cycle",""}},
        {"A",{{'A','A'}},{"cycle",""}},
        {"",{},{"unique",""}},
        {"FECBDA",{{'A','B'},{'B','D'},{'A','C'},{'C','E'},{'D','F'},{'E','F'}},{"multiple","ABCDEF"}},
        {"CABD",{{'D','A'},{'A','C'},{'C','B'},{'D','B'}},{"unique","DACB"}},
        {"ABC",{},{"multiple","ABC"}}
    }){
        auto [status,order]=solve(test.nodes,test.edges);
        if(Answer{status,order}!=test.expected) throw std::logic_error("unexpected topology");
        std::cout<<status<<" "<<(order.empty()?"-":order)<<"\n";
    }
    for(const auto& test:std::vector<std::pair<Text,Edges>>{{"AB",{{'A','C'}}},{"AA",{}},{"AB",{{'A','B'},{'A','B'}}}}){
        try{solve(test.first,test.second);}catch(const std::invalid_argument&){std::cout<<"rejected\n";continue;}
        throw std::logic_error("accepted invalid input");
    }
}

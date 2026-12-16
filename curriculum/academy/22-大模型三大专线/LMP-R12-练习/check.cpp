#include <algorithm>
#include <array>
#include <iostream>
#include <stdexcept>
#include <string>
using Line=std::array<std::string,3>;
const std::array<std::string,4> keys{"AX1","AX2","AY1","BX1"};
const std::array<std::string,4> witnesses{"w01","w02","w03","w04"};
using Ledger=std::array<std::array<char,4>,4>;
std::size_t index(const std::array<std::string,4>& a,const std::string& key) {
    auto it=std::find(a.begin(),a.end(),key);
    if(it==a.end()) throw std::invalid_argument("scope or witness");
    return static_cast<std::size_t>(it-a.begin());
}
Ledger load(std::initializer_list<Line> lines) {
    Ledger out{};
    for(const auto& [k,w,p]:lines) {
        if(p!="+"&&p!="-") throw std::invalid_argument("sign");
        auto& slot=out[index(keys,k)][index(witnesses,w)];
        if(slot&&slot!=p.front()) throw std::invalid_argument("collision");
        slot=p.front();
    }
    return out;
}
Ledger combine(Ledger left,const Ledger& right) {
    for(std::size_t k=0;k<left.size();++k)
        for(std::size_t w=0;w<left[k].size();++w) {
            auto& a=left[k][w];char b=right[k][w];
            if(a&&b&&a!=b) throw std::invalid_argument("collision");
            if(b) a=b;
        }
    return left;
}
std::string report(const Ledger& data,std::size_t k) {
    std::string yes,no;
    unsigned state=0;
    for(std::size_t w=0;w<witnesses.size();++w) {
        auto bit=data[k][w];
        if(!bit) continue;
        auto& out=(bit=='+'?yes:no);
        state|=(bit=='+'?1u:2u);
        if(!out.empty()) out+=",";
        out+=witnesses[w];
    }
    const std::array<std::string,4> terms{"absent","supports","disputes","conflict"};
    return keys[k]+" "+terms[state]+" support="+(yes.empty()?"-":yes)+" dispute="+(no.empty()?"-":no);
}
void need(bool ok){if(!ok)throw std::runtime_error("check");}
int main(){
    std::array<Ledger,3> parts{load({{"AX1","w01","+"},{"AX2","w03","+"}}),
      load({{"AX1","w02","-"},{"AY1","w04","-"}}),load({{"AX1","w01","+"}})};
    auto base=combine(combine(parts[0],parts[1]),parts[2]);
    need(combine(base,base)==base);
    std::array<int,3> ids{0,1,2};
    do{
        const auto& a=parts[ids[0]],&b=parts[ids[1]],&c=parts[ids[2]];
        need(combine(combine(a,b),c)==base&&combine(a,combine(b,c))==base);
    }while(std::next_permutation(ids.begin(),ids.end()));
    std::cout<<"permutations-grouping-duplicates ok\n";
    const std::array<std::string,4> expected{
        "AX1 conflict support=w01 dispute=w02","AX2 supports support=w03 dispute=-",
        "AY1 disputes support=- dispute=w04","BX1 absent support=- dispute=-"};
    for(std::size_t k=0;k<keys.size();++k){
        auto show=report(base,k);need(show==expected[k]);std::cout<<show<<"\n";
    }
    const std::array<Line,3> bad{{{"AX0","w03","+"},{"AX1","w01","-"},{"AX1","w00","+"}}};
    for(const auto& row:bad){
        bool rejected=false;
        try{(void)combine(base,load({row}));}catch(const std::invalid_argument&){rejected=true;}
        need(rejected);std::cout<<"bad-witness-or-scope rejected\n";
    }
    auto next=base;next[0][1]=0;
    need(combine(base,next)==base);
    std::cout<<"recomputed "<<report(next,0)<<"\n";
}

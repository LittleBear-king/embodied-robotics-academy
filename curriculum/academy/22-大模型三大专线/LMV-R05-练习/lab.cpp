#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
using Text=std::string;
using Row=std::tuple<char,Text,Text>;
using Rows=std::vector<Row>;
using Out=std::array<int,7>;
const Text truth="O0I1OI", alphabet="O0I1";
Out report(const Rows& records){
    std::map<char,unsigned> guesses;
    std::set<char> abstentions;
    for(auto [slot,state,seq]:records){
        if(slot<'a'||slot>'f'||guesses.count(slot)||abstentions.count(slot)) throw std::invalid_argument("slot");
        if(state=="abstain" && seq.empty()){abstentions.insert(slot);continue;}
        if(state!="guess" || seq.empty()) throw std::invalid_argument("state");
        unsigned mask=0;
        for(char c:seq){
            auto pos=alphabet.find(c);
            if(pos==Text::npos || (mask & (1u<<pos))) throw std::invalid_argument("candidate");
            mask |= 1u<<pos;
        }
        guesses.emplace(slot,mask);
    }
    Out out{};
    for(unsigned i=0;i<truth.size();++i){
        const auto slot=static_cast<char>('a'+i);
        if(abstentions.count(slot)){++out[5];continue;}
        auto it=guesses.find(slot);
        if(it==guesses.end()){++out[6];continue;}
        ++out[0];
        unsigned mask=it->second, n=0;
        for(unsigned k=0;k<4;++k) if((mask>>k)&1u) ++n;
        out[2]+=n;
        bool hit=mask&(1u<<alphabet.find(truth[i]));
        out[1]+=hit;
        if(n==1){++out[3];out[4]+=hit;}
    }
    return out;
}
int main(){
    Rows flood, exact, noask;
    for(unsigned i=0;i<truth.size();++i){
        char s=static_cast<char>('a'+i);
        flood.emplace_back(s,"guess",alphabet);
        exact.emplace_back(s,"guess",Text(1,truth[i]));
        noask.emplace_back(s,"abstain","");
    }
    const std::vector<std::pair<Rows,Out>> samples{
       {{{'a',"guess","O0"},{'b',"guess","O"},{'c',"guess","I"},{'d',"abstain",""},{'f',"guess","I1"}},{4,3,6,2,1,1,1}},
       {flood,{6,6,24,0,0,0,0}}, {exact,{6,6,6,6,6,0,0}}, {noask,{0,0,0,0,0,6,0}},
       {{},{0,0,0,0,0,0,6}}
    };
    for(auto [rows,expected]:samples){
        Out r=report(rows);
        if(r!=expected) throw std::logic_error("bad report");
        for(unsigned i=0;i<r.size();++i) std::cout<<(i?" ":"")<<r[i];
        std::cout<<"\n";
    }
    for(const Rows& rows:std::vector<Rows>{{{'a',"guess","OO"}},{{'a',"guess","X"}},{{'a',"guess",""}},
        {{'a',"abstain","O"}},{{'z',"guess","I"}},{{'a',"abstain",""},{'a',"guess","O"}}}){
        try{report(rows);}catch(const std::invalid_argument&){std::cout<<"rejected\n";continue;}
        throw std::logic_error("accepted invalid data");
    }
}

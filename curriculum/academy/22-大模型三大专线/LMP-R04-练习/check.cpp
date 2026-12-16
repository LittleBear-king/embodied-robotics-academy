#include <array>
#include <iostream>
#include <numeric>
#include <algorithm>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using Fixture=std::vector<std::pair<char,std::string>>;
using Four=std::array<int,4>;
struct Audit { Four totals{}, paths{}; std::array<int,7> cross{}; };
Audit compute(const Fixture& f) {
    Audit audit;
    for(char id='A';id<='G';++id) {
        std::string bits;
        int found=0;
        for(const auto& row:f)
            if(row.first==id) { bits=row.second; ++found; }
        if(found!=1||bits.size()!=4||bits.find_first_not_of("01")!=std::string::npos)
            throw std::invalid_argument("identity or cell");
        int a=bits[0]-'0',b=bits[1]-'0',c=bits[2]-'0',d=bits[3]-'0';
        audit.paths[0]+=c-a; audit.paths[1]+=d-c;
        audit.paths[2]+=b-a; audit.paths[3]+=d-b;
        audit.cross[id-'A']=(d-c)-(b-a);
    }
    if(f.size()!=audit.cross.size()) throw std::invalid_argument("cohort");
    for(const auto& row:f)
        for(std::size_t i=0;i<audit.totals.size();++i) audit.totals[i]+=row.second[i]-'0';
    return audit;
}
void need(bool ok) { if(!ok) throw std::runtime_error("failed"); }
void reject(const char* label,const Fixture& rows) {
    try { (void)compute(rows); }
    catch(const std::invalid_argument&) { std::cout<<label<<" rejected\n";return; }
    throw std::runtime_error(label);
}
template<typename T> void emit(const char* label,const T& vals) {
    std::cout<<label;
    for(auto x:vals) std::cout<<" "<<x;
    std::cout<<"\n";
}
int main() {
    const Fixture input{{'A',"0011"},{'B',"0111"},{'C',"1010"},{'D',"0001"},
                        {'E',"1100"},{'F',"0000"},{'G',"0001"}};
    const auto out=compute(input);
    need(out.totals==Four{2,2,3,4});
    need(out.paths==Four{1,1,0,2});
    need(out.cross==std::array<int,7>{0,-1,0,1,0,0,1});
    const auto reordered=compute(Fixture(input.rbegin(),input.rend()));
    need(reordered.totals==out.totals && reordered.paths==out.paths && reordered.cross==out.cross);
    auto changed=input; changed.erase(changed.begin()); reject("missing",changed);
    changed=input;changed.back()=changed.front();reject("same-count-duplicate",changed);
    changed=input;changed.front().second.pop_back();reject("missing-cell",changed);
    changed=input;changed.front().first='X';reject("unknown-identity",changed);
    int interaction=std::accumulate(out.cross.begin(),out.cross.end(),0);
    need(interaction==out.paths[1]-out.paths[2] && interaction==out.paths[3]-out.paths[0]);
    need(out.paths[0]+out.paths[1]==out.totals[3]-out.totals[0]);
    need(out.paths[2]+out.paths[3]==out.totals[3]-out.totals[0]);
    emit("totals",out.totals);
    emit("paths",out.paths);
    emit("row-interactions",out.cross);
    std::cout<<"aggregate-interaction "<<interaction<<"\n";
}

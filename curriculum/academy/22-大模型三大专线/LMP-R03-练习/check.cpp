#include <algorithm>
#include <array>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
struct Card { std::string id; bool e,p; };
using Rows=std::vector<Card>;
using Frame=std::array<int,4>;

Frame tally(const Rows& rows) {
    std::vector<std::string> seen;
    for(const auto& r:rows) {
        if(r.id.empty()) throw std::invalid_argument("identity");
        seen.push_back(r.id);
    }
    std::sort(seen.begin(),seen.end());
    if(std::adjacent_find(seen.begin(),seen.end())!=seen.end())
        throw std::invalid_argument("overlap");
    Frame out{};
    auto it=out.begin();
    for(bool e:{false,true})
        for(bool p:{false,true})
            *it++=static_cast<int>(std::count_if(rows.begin(),rows.end(),
                    [=](const auto& r){return r.e==e && r.p==p;}));
    return out;
}
void verify(const std::string& note,bool ok) {
    if(!ok) throw std::runtime_error(note);
    std::cout<<note<<" ok\n";
}
int main() {
    Rows cards{{"A",0,0},{"B",0,0},{"C",0,1},{"D",1,0},{"E",1,1},{"F",1,1},{"G",1,1}};
    auto out=tally(cards);
    verify("anchor",out==Frame{2,1,1,3});
    verify("permutation",tally(Rows(cards.rbegin(),cards.rend()))==out);
    Rows left,right;
    for(std::size_t i=0;i<cards.size();++i) (i%2 ? right:left).push_back(cards[i]);
    auto l=tally(left), r=tally(right);
    for(std::size_t i=0;i<l.size();++i) l[i]+=r[i];
    verify("disjoint-union",l==out);
    auto changed=cards;
    for(auto& c:changed) {c.e=!c.e;c.p=!c.p;}
    auto reversed=out;
    std::reverse(reversed.begin(),reversed.end());
    verify("joint-complement",tally(changed)==reversed);
    for(auto& c:changed) c.e=!c.e;
    auto predicted=tally(changed);
    verify("prediction-complement",predicted==Frame{1,2,3,1});
    verify("diagonal-change",out.front()+out.back()==5 && predicted.front()+predicted.back()==2);
    auto bad=cards;
    bad.push_back(cards.front());
    bool rejected=false;
    try { (void)tally(bad); } catch(const std::invalid_argument&) { rejected=true; }
    verify("reject-overlap",rejected);
    verify("empty-neutral",tally({})==Frame{});
    verify("asymmetric-anchor",tally({{"Z",0,1}})==Frame{0,1,0,0});
    Frame zero{}, permuted_zero{};
    std::reverse(permuted_zero.begin(),permuted_zero.end());
    Frame two_zeros{};
    for(std::size_t i=0;i<zero.size();++i) two_zeros[i]=zero[i]+zero[i];
    verify("mutant-relative-blind",zero==permuted_zero && zero==two_zeros);
    verify("mutant-absolute-caught",zero!=out && cards.size()!=0);
}

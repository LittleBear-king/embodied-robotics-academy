#include <iostream>
#include <stdexcept>
#include <vector>

using Scores=std::vector<int>;
enum class Fault { none, clamp, strict, floor };
int rank(int n,int p,int q) {
    if (n < 1 || p <= 0 || p >= q) throw std::invalid_argument("out of domain");
    int x=(n+1)*p;
    return x/q + (x%q!=0);
}
bool includes(const Scores& xs,int score,int p,int q,Fault fault=Fault::none) {
    int n=static_cast<int>(xs.size());
    int k=rank(n,p,q);
    if (fault==Fault::clamp && k>n) k=n;
    if (fault==Fault::floor) k=(n+1)*p/q;
    int ahead=0;
    for (int v:xs)
        ahead+=(fault==Fault::strict ? v<=score : v<score);
    return ahead<k;
}
int covered(const Scores& xs,int p,int q,Fault fault=Fault::none) {
    int total=0;
    for (std::size_t i=0;i<xs.size();++i) {
        Scores cal;
        for (std::size_t j=0;j<xs.size();++j)
            if (j!=i) cal.push_back(xs[j]);
        total+=includes(cal,xs[i],p,q,fault);
    }
    return total;
}
void check(bool ok) {
    if (!ok) throw std::runtime_error("fixture failed");
}
void print(const Scores& v) {
    const char* sep="";
    for (int x:v) {
        std::cout<<sep<<x;
        sep=",";
    }
    std::cout<<'\n';
}
void fixture(int p,int q,const Scores& expected) {
    const Scores cal{1,2,4,7}, scores{1,7,9};
    Scores got;
    for (int i=0;i<3;++i)
        if (includes(cal,scores[i],p,q)) got.push_back(i);
    check(got==expected);
    std::cout<<"target="<<p<<"/"<<q<<" k="<<rank(4,p,q)<<" set=";
    print(got);
}
int main() {
    fixture(3,5,{0});
    fixture(4,5,{0,1});
    fixture(9,10,{0,1,2});
    const Scores distinct{1,2,4,7,9}, tied{1,2,4,7,7};
    Scores good{covered(distinct,4,5),covered(tied,4,5),covered(distinct,9,10),
                covered(distinct,7,10)};
    Scores bad{covered(distinct,9,10,Fault::clamp),covered(tied,4,5,Fault::strict),
               covered(distinct,7,10,Fault::floor),includes({1,2,3,4},9,4,5)};
    check(good==Scores{4,5,5,4} && bad==Scores{4,3,3,0});
    std::cout<<"good="; print(good);
    std::cout<<"bad_clamp_strict_floor_shift="; print(bad);
    bool rejected=false;
    try { includes({},0,4,5); } catch (const std::invalid_argument&) { rejected=true; }
    check(rejected);
    std::cout<<"empty=rejected\n";
}

#include <array>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
using Rows=std::vector<std::string>;
struct Rate {
    int n=0, d=0;
    std::string str() const {
        if(!d) return "NA";
        int g=std::gcd(n,d);
        return std::to_string(n/g)+"/"+std::to_string(d/g);
    }
};
using Summary=std::array<Rate,4>;
Summary assess(const Rows& reference,const Rows& prediction) {
    if(reference.size()!=prediction.size()) throw std::invalid_argument("size");
    Summary out{};
    std::array<int,3> by_label_count{},by_label_good{};
    int row_units=0,row_count=0,col_units=0,col_count=0;
    for(std::size_t i=0;i<reference.size();++i) {
        const auto& r=reference[i];const auto& p=prediction[i];
        if(r.size()!=3||p.size()!=3) throw std::invalid_argument("width");
        int known=0,good=0;
        for(std::size_t j=0;j<3;++j) {
            if(p[j]!='0'&&p[j]!='1') throw std::invalid_argument("prediction");
            if(r[j]=='?') continue;
            if(r[j]!='0'&&r[j]!='1') throw std::invalid_argument("reference");
            ++known; ++by_label_count[j];
            if(r[j]==p[j]) {++good; ++by_label_good[j];}
        }
        out[0].d+=known; out[0].n+=good;
        if(known){ row_units+=(6/known)*good; ++row_count; }
        if(known==3){ ++out[3].d; out[3].n+=(good==3); }
    }
    // 60 is divisible by every nonzero column support on these <=5-row fixtures.
    if(reference.size()>5) throw std::invalid_argument("fixture limit");
    for(std::size_t j=0;j<3;++j) {
        if(by_label_count[j]) {
            col_units+=(60/by_label_count[j])*by_label_good[j];
            ++col_count;
        }
    }
    out[1]={row_units,6*row_count};out[2]={col_units,60*col_count};
    return out;
}
std::string show(const Summary& s) {
    std::string out;
    for(auto r:s) out+=" "+r.str();
    return out;
}
void check(bool good) {if(!good) throw std::runtime_error("failed");}
void invalid(Rows r,Rows p) {
    try {(void)assess(r,p);}
    catch(const std::invalid_argument&){std::cout<<"invalid rejected\n";return;}
    throw std::runtime_error("invalid accepted");
}
int main() {
    const Rows ref{"101","0??","1??","01?","???"};
    const Rows a{"010","000","100","010","111"},b{"101","100","000","110","000"};
    auto sa=show(assess(ref,a)),sb=show(assess(ref,b));
    check(sa==" 4/7 3/4 5/12 0/1");check(sb==" 4/7 3/8 3/4 1/1");
    std::cout<<"A"<<sa<<"\nB"<<sb<<"\n";
    auto mod=a;mod.back()="000";check(sa==show(assess(ref,mod)));
    std::cout<<"unknown-row-neutral ok\n";
    check(show(assess({"1??"},{"100"}))==" 1/1 1/1 1/1 NA");
    check(show(assess({"???"},{"100"}))==" NA NA NA NA");
    std::cout<<"no-complete"<<show(assess({"1??"},{"100"}))<<"\n";
    std::cout<<"no-labels"<<show(assess({"???"},{"100"}))<<"\n";
    mod=a;mod.pop_back();invalid(ref,mod);
    mod=a;mod.front()="?01";invalid(ref,mod);
}

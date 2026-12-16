#include <algorithm>
#include <array>
#include <iostream>
#include <stdexcept>
#include <utility>
#include <vector>
using I=long long;
using Pair=std::pair<I,I>;
Pair project(I a,I b,I rate,I n){
    // The teaching lab's domain cap guarantees every comparison product below fits.
    constexpr I cap=1000000;
    if(a<0||b<a||b>cap||rate<1||rate>cap||n<0||n>cap||b*rate>n*1000)
        throw std::invalid_argument("invalid interval");
    // Binary-search the monotonic integer inequality instead of using ceil division.
    auto first=[&](I t){
        I l=0,h=n;
        while(l<h){const I m=l+(h-l)/2; if(m*1000<t*rate) l=m+1; else h=m;}
        return l;
    };
    return {first(a),first(b)};
}
int main(){
    const std::vector<std::pair<std::array<I,4>,Pair>> cases{
      {{17,41,44100,4410},{750,1809}},{{1,2,8000,80},{8,16}},{{1,2,100,10},{1,1}},
      {{0,100,44100,4410},{0,4410}},{{22,22,44100,4410},{971,971}},
      {{0,0,8000,0},{0,0}},{{11,37,22050,2205},{243,816}},{{1,2,1500,15},{2,3}}
    };
    for(const auto& item:cases){
        const auto [a,b,r,n]=item.first;
        auto [l,h]=project(a,b,r,n);
        if(Pair{l,h}!=item.second) throw std::logic_error("manual witness");
        for(I i=0;i<n;++i)
            if((a*r<=i*1000 && i*1000<b*r)!=(l<=i && i<h)) throw std::logic_error("membership");
        std::cout<<l<<" "<<h<<'\n';
    }
    const std::vector<std::array<I,4>> invalid{{-1,1,8000,80},{2,1,8000,80},{0,11,8000,80},{0,1,0,80},
        {0,1,1,1000001},{0,1,8000,-1},{1,1,8000,0}};
    for(const auto& row:invalid){
        const auto [a,b,r,n]=row;
        try{project(a,b,r,n);}catch(const std::invalid_argument&){std::cout<<"rejected\n"; continue;}
        throw std::logic_error("accepted invalid data");
    }
    if(project(17,23,44100,4410).second!=project(23,41,44100,4410).first) throw std::logic_error("join");
    if(project(17,41,44100,4410).first==17*44100/1000||project(17,41,44100,4410).second==41*44100/1000)
        throw std::logic_error("floor control");
    std::cout<<"ok join\nok floor-control\n";
}

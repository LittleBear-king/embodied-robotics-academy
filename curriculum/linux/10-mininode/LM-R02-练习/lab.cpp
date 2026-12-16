#include <cstdio>
#include <iostream>
#include <string>
#include <tuple>
using namespace std;
bool leap(int y) {return y%4==0 && (y%100!=0 || y%400==0);}
int length(int y,int m) {
    constexpr int a[]={31,28,31,30,31,30,31,31,30,31,30,31};
    return a[m-1]+(m==2 && leap(y));
}
// Number of complete days before January 1, with 0001-01-01 as day 0 (Monday).
int start(int y) {int t=y-1;return 365*t+t/4-t/100+t/400;}
int ordinal(int y,int m,int d) {
    int k=start(y)+d-1;
    for(int j=1;j<m;++j)k+=length(y,j);
    return k;
}
int week1(int y) {int jan4=start(y)+3;return jan4-jan4%7;}
tuple<int,int,int> iso(int y,int k) {
    if(k<week1(y)) --y;
    else if(k>=week1(y+1)) ++y;
    return {y,1+(k-week1(y))/7,1+k%7};
}
int decode(int wy,int w,int wd){
    if(w<1 || w>(week1(wy+1)-week1(wy))/7 || wd<1 || wd>7) return -1;
    return week1(wy)+7*(w-1)+wd-1;
}
string make_label(int y,int m,int d) {
    if(m<1 || m>12 || d<1 || d>length(y,m))return "INVALID";
    auto [wy,w,wd]=iso(y,ordinal(y,m,d));
    char out[32];
    snprintf(out,sizeof out,"%04d-W%02d-%d",wy,w,wd);
    return out;
}
struct Case{int y,m,d;string expected;};
int main(){
    for(const auto &c: {
        Case{2014,12,28,"2014-W52-7"}, {2014,12,29,"2015-W01-1"},
        {2015,1,4,"2015-W01-7"}, {2015,12,31,"2015-W53-4"},
        {2016,1,1,"2015-W53-5"}, {2016,1,4,"2016-W01-1"},
        {2019,12,30,"2020-W01-1"}, {2020,2,29,"2020-W09-6"},
        {2020,12,31,"2020-W53-4"}, {2021,1,3,"2020-W53-7"},
        {2021,1,4,"2021-W01-1"}, {2021,2,29,"INVALID"}
    }){
        const auto actual=make_label(c.y,c.m,c.d);
        if(actual!=c.expected){cerr<<"wrong label\n";return 1;}
        printf("%04d-%02d-%02d:%s\n",c.y,c.m,c.d,actual.c_str());
    }
    for(int y=2000;y<2400;++y)for(int k=start(y);k<start(y+1);++k){
        auto [wy,w,wd]=iso(y,k);
        if(decode(wy,w,wd)!=k || iso(y+400,k+146097)!=make_tuple(wy+400,w,wd))return 2;
    }
    if(make_label(2016,1,1)=="2016-W53-5" ||
       make_label(2021,1,3)=="2021-W53-7" || decode(2021,53,1)!=-1)return 3;
    cout<<"cycle:146097;negative:civil-year-label,invalid-W53\n";
}

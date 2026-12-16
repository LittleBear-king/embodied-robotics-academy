#include <iomanip>
#include <iostream>
#include <numeric>
#include <string>
#include <string_view>

struct Case { long long w,h,vw,vh,a,b; std::string_view want; };
std::string q(long long n,long long d) {
    auto g = std::gcd(n,d);
    return std::to_string(n/g)+"/"+std::to_string(d/g);
}
std::string fit(Case c) {
    auto [w,h,vw,vh,a,b,expected] = c;
    if (w < 1 || h < 1 || vw < 1 || vh < 1 || w > 1000 || h > 1000 || vw > 1000 || vh > 1000)
        return "SIZE";
    if (a < 0 || a > 2 || b < 0 || b > 2) return "ALIGN";
    const bool width_limited = vw*h <= vh*w;
    const auto n = width_limited ? vw : vh, d = width_limited ? w : h;
    return q(n,d)+","+q(n*w,d)+","+q(n*h,d)+","+
           q(a*(vw*d-n*w),2*d)+","+q(b*(vh*d-n*h),2*d);
}
int main() {
    Case cases[]{
        {4,2,8,4,1,1,"2/1,8/1,4/1,0/1,0/1"},
        {4,2,8,8,1,1,"2/1,8/1,4/1,0/1,2/1"},
        {4,2,8,8,1,2,"2/1,8/1,4/1,0/1,4/1"},
        {4,2,8,8,1,0,"2/1,8/1,4/1,0/1,0/1"},
        {3,5,8,6,1,1,"6/5,18/5,6/1,11/5,0/1"},
        {3,5,8,6,2,1,"6/5,18/5,6/1,22/5,0/1"},
        {6,3,5,8,1,1,"5/6,5/1,5/2,0/1,11/4"},
        {999,1000,1000,999,1,1,"999/1000,998001/1000,999/1,1999/2000,0/1"},
        {0,3,5,8,4,1,"SIZE"},{6,3,5,8,4,1,"ALIGN"},{6,3,1001,8,1,1,"SIZE"}
    };
    int i = 0;
    for (auto c : cases) {
        auto got = fit(c);
        if (got != c.want) return 1;
        std::cout << std::setw(2) << std::setfill('0') << ++i << ' ' << got << '\n';
    }
}

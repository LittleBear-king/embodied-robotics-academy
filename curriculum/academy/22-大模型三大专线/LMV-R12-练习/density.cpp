#include <cstdint>
#include <iostream>
#include <numeric>
#include <optional>
#include <string>
#include <vector>
struct D {std::int64_t x,y,u;};
struct Case {std::int64_t w,h;std::optional<D> d;std::string expected;};
std::string rational(std::int64_t n,std::int64_t d){
    const auto g=std::gcd(n,d);
    return std::to_string(n/g)+(d/g==1 ? "" : "/"+std::to_string(d/g));
}
std::string exact(Case c){
    if(c.w<=0||c.h<=0||c.w>=2147483648LL||c.h>=2147483648LL) return "reject";
    const auto dims=std::to_string(c.w)+"x"+std::to_string(c.h);
    if(!c.d) return dims+"|aspect=1|extent=unknown";
    const auto [x,y,unit] = *c.d;
    if(x<1||y<1||x>4294967295LL||y>4294967295LL||(unit!=0&&unit!=1))return "reject";
    // The pitch ratio can be reduced before doing any physical size calculation.
    const auto g=std::gcd(x,y);
    std::string out=dims+"|aspect="+rational(y/g,x/g)+"|extent=";
    if(unit==0)return out+"unknown";
    const auto gx=std::gcd(c.w,x),gy=std::gcd(c.h,y);
    return out+rational((c.w/gx)*1000,x/gx)+"x"+rational((c.h/gy)*1000,y/gy)+"mm";
}
int main(){
    const std::vector<Case> input{
        {640,480,std::nullopt,"640x480|aspect=1|extent=unknown"},
        {640,480,D{8000,4000,0},"640x480|aspect=1/2|extent=unknown"},
        {640,480,D{8000,4000,1},"640x480|aspect=1/2|extent=80x120mm"},
        {640,480,D{16000,8000,1},"640x480|aspect=1/2|extent=40x60mm"},
        {1,1,D{3000,7000,1},"1x1|aspect=7/3|extent=1/3x1/7mm"},
        {800,600,D{10000,10000,1},"800x600|aspect=1|extent=80x60mm"},
        {640,480,D{0,4000,1},"reject"},
        {640,480,D{8000,4000,2},"reject"},
        {0,480,std::nullopt,"reject"},
        {2147483647,1,D{4294967295LL,1,1},"2147483647x1|aspect=1/4294967295|extent=429496729400/858993459x1000mm"},
    };
    int i=0;
    for(const auto& c:input){
        const auto out=exact(c);
        if(out!=c.expected) return 2;
        std::cout << ++i << " " << out << "\n";
    }
}

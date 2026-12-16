#include <array>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Rows=std::vector<std::array<int,3>>;
Rows index(const std::string& s) {
    Rows out{{0,0,0}};
    int b=0,u=0,n=0,end=static_cast<int>(s.size());
    while(b<end){
        unsigned h=static_cast<unsigned char>(s[b]); int k; unsigned p,min;
        if(h<128){k=1;p=h;min=0;}
        else if(h>=0xc2 && h<=0xdf){k=2;p=h&31;min=0x80;}
        else if(h>=0xe0 && h<=0xef){k=3;p=h&15;min=0x800;}
        else if(h>=0xf0 && h<=0xf4){k=4;p=h&7;min=0x10000;}
        else throw std::invalid_argument("lead");
        if(k>end-b) throw std::invalid_argument("truncated");
        for(int i=1;i<k;++i){
            unsigned v=static_cast<unsigned char>(s[b+i]);
            if((v&0xc0)!=0x80) throw std::invalid_argument("tail");
            p=(p<<6)|(v&63);
        }
        if(p<min || p>0x10ffff || (p>=0xd800 && p<=0xdfff)) throw std::invalid_argument("scalar");
        b+=k; u+=p>0xffff?2:1;
        out.push_back({++n,b,u});
    }
    return out;
}
using Pair=std::array<int,2>;
Pair project(const Rows& r,int s,int t,int a,int b){
    if(a>b) throw std::invalid_argument("reversed");
    auto point=[&](int p){for(auto row:r) if(row[s]==p) return row[t]; throw std::invalid_argument("boundary");};
    return {point(a),point(b)};
}
void check(const char* n,bool ok){if(!ok) throw std::logic_error(n); std::cout<<"ok "<<n<<'\n';}
template<class F> bool fails(F f){try{f();}catch(const std::invalid_argument&){return true;}return false;}
int main(){
    std::string raw=u8"甲A\U0001f9eae\u0301乙";
    auto r=index(raw);
    std::cout<<"boundaries"; for(auto row:r) std::cout<<" "<<row[0]<<","<<row[1]<<","<<row[2]; std::cout<<'\n';
    check("oracle",r==Rows{{0,0,0},{1,3,1},{2,4,2},{3,8,4},{4,9,5},{5,11,6},{6,14,7}});
    check("span",project(r,2,1,2,6)==Pair{4,11});
    bool same=true;
    for(int s=0;s<3;++s) for(int t=0;t<3;++t)
        for(size_t i=0;i<r.size();++i) for(size_t j=i;j<r.size();++j){
            auto p=project(r,s,t,r[i][s],r[j][s]);
            same &= project(r,t,s,p[0],p[1])==Pair{r[i][s],r[j][s]};
        }
    check("roundtrip",same);
    struct Span{const char* n;int s,a,b;};
    for(auto x:{Span{"inside-byte",1,1,3},Span{"inside-surrogate",2,3,4},Span{"reversed",0,4,3},Span{"past-end",1,0,15},Span{"negative",1,-1,3}})
        check(x.n,fails([&]{project(r,x.s,0,x.a,x.b);}));
    struct Invalid{const char* n; std::string str;};
    for(const auto& x:{Invalid{"overlong","\xc0\x80"},Invalid{"surrogate","\xed\xa0\x80"},Invalid{"too-large","\xf4\x90\x80\x80"},Invalid{"truncated","\xe7\x94"},Invalid{"continuation","\x80"},Invalid{"bad-tail","\xe7\x41\x80"}})
        check(x.n,fails([&]{index(x.str);}));
    std::string nfc=u8"甲A\U0001f9ea\u00e9乙";
    check("normalization-new-revision",raw!=nfc && index(nfc).back()==std::array<int,3>{5,13,6});
    std::string edited=u8"甲B\U0001f9eae\u0301乙";
    check("same-length-new-revision",raw!=edited && r==index(edited));
    check("empty",index("")==Rows{{0,0,0}} && project(index(""),0,2,0,0)==Pair{0,0});
}

#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
using I = std::int64_t;
constexpr I K = 255, D = K*K;
I quant(I n, I d) { return (2*n+d)/(2*d); }
int main(int argc, char** argv) {
  const std::string mode = argc > 1 ? argv[1] : "good";
  if (mode!="good" && mode!="twice" && mode!="swap" && mode!="early" && mode!="dark") return 2;
  std::ifstream in("vectors.txt");
  if (!in) return 2;
  int i = -1;
  for (std::string l; std::getline(in,l);) {
    ++i;
    if (!l.empty() && l.front()=='#') continue;
    std::array<I,8> v{};
    std::istringstream row(l);
    for (I& x : v) if (!(row>>x) || x<0 || x>K) return 2;
    std::string extra;
    if (row>>extra) return 2;
    auto [c,a,d,b,g,h,u,w] = v;
    if (mode=="swap") { std::swap(c,d); std::swap(a,b); }
    const I residual=(K-a)*(K-b);
    I fg = c*a*K+d*b*(K-a);
    if (mode=="twice") fg -= c*a*(K-a);
    if (mode=="early") fg=quant(fg,D)*D;
    auto bytes = [&](I bg) {
      if (mode=="dark") bg=0;
      return quant(fg+bg*residual,D);
    };
    const I x=bytes(g), y=bytes(h);
    if (x!=u || y!=w) { std::cerr << "vector " << i << " failed\n"; return 1; }
    std::cout<<i<<' '<<x<<' '<<y<<'\n';
  }
  if (quant(1,2)!=1 || quant(3,2)!=2) return 1;
  std::cout<<"ties 1 2\n";
}

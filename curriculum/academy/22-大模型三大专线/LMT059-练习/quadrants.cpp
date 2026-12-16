#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

using Card = std::pair<int, int>;
using Cards = std::vector<Card>;
struct Counts { int n, up, down; };
Counts compare(const Cards& left, const Cards& right) {
  if (left.empty() || left.size()!=right.size()) throw std::invalid_argument("size");
  std::map<int, int> by_id;
  for (const auto& [id, b] : left)
    if ((b!=0 && b!=1) || !by_id.emplace(id,b).second)
      throw std::invalid_argument("left");
  Counts c{static_cast<int>(left.size()),0,0};
  for (const auto& [id,b] : right) {
    const auto pos=by_id.find(id);
    if ((b!=0 && b!=1)||pos==by_id.end()) throw std::invalid_argument("right");
    if (b>pos->second) ++c.up;
    if (b<pos->second) ++c.down;
    by_id.erase(pos);
  }
  return c;
}
std::string fraction(Counts c) {
  const int d=c.up-c.down, g=std::gcd(d,c.n);
  return std::to_string(d/g)+(c.n==g?"":"/"+std::to_string(c.n/g));
}
const char* general(Counts c) { return 8LL*(c.up-c.down)>=-c.n?"retain":"forget"; }
const char* domain(Counts c) { return 4LL*(c.up-c.down)>=c.n?"gain":"no_gain"; }
Cards cards(std::initializer_list<int> bs) {
  Cards r;
  int i=0;
  for(int b:bs) r.emplace_back(i++,b);
  return r;
}
Cards rev(Cards c) { std::reverse(c.begin(),c.end()); return c; }
void require(bool ok) { if (!ok) throw std::logic_error("check"); }
Cards bits(int x) { return cards({(x>>2)&1,(x>>1)&1,x&1}); }
int sum(const Cards& c) { int n=0; for (auto a:c) n+=a.second; return n; }

int main() {
  const auto g0=cards({1,1,1,1,1,1,0,0}), d0=cards({1,1,1,0,0,0,0,0});
  const std::array<Cards,2> g={cards({1,1,1,1,1,0,0,0}),cards({1,1,1,1,0,0,0,0})};
  const std::array<Cards,2> d={cards({1,1,1,1,1,1,0,0}),cards({1,1,1,1,0,0,0,0})};
  int n=0;
  for(int a=0;a<8;++a) for(int b=0;b<8;++b)
    for(int c=0;c<8;++c) for(int e=0;e<8;++e) {
      const Counts q=compare(bits(a),rev(bits(b))), t=compare(bits(c),rev(bits(e)));
      const int dq=sum(bits(b))-sum(bits(a)), dt=sum(bits(e))-sum(bits(c));
      require(q.up-q.down==dq && t.up-t.down==dt);
      require(std::string(general(q))==(dq>=0?"retain":"forget"));
      require(std::string(domain(t))==(dt>=1?"gain":"no_gain"));
      ++n;
    }
  const std::array<std::pair<Cards,Cards>,5> bads{{
    {{},{}}, {{{0,0},{0,1}},{{0,0},{1,0}}}, {{{0,0}},{{1,0}}},
    {{{0,-1}},{{0,1}}}, {{{0,0}},{{0,2}}}
  }};
  int rejected=0;
  for (const auto& [left,right]:bads) {
    try { compare(left,right); } catch(const std::invalid_argument&) { ++rejected; }
  }
  require(rejected==5);
  require(std::string(domain(compare(cards({0,0,0,0}),cards({0,1,0,0}))))=="gain");
  const Counts z=compare(g0,cards({1,1,1,1,0,0,1,1}));
  require(z.up==2 && z.down==2);
  std::cout << "{\"grid\": " << n << ", \"quadrants\": {";
  for(int i=0;i<2;++i) for(int j=0;j<2;++j){
    if (i||j) std::cout << ", ";
    const Counts q=compare(g0,rev(g[i])), t=compare(d0,rev(d[j]));
    std::cout << "\"" << i+1 << j+1 << "\": [\"" << fraction(q) << "\", \""
              << fraction(t) << "\", \"" << general(q) << "\", \"" << domain(t) << "\"]";
  }
  std::cout << "}, \"rejected\": " << rejected << ", \"turnover\": [\""
            << fraction(z) << "\", " << z.up << ", " << z.down << "]}\n";
}

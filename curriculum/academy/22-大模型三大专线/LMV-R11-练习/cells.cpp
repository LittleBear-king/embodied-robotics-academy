#include <algorithm>
#include <fstream>
#include <iostream>
#include <set>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>
struct Cell { std::string id,text; int r,c,h,w; };
std::string solve(int n,int m,std::vector<Cell> cells,const std::string& mode) {
  if (!(1<=n&&n<=16&&1<=m&&m<=16)) return "invalid_record";
  std::set<std::string> ids;
  for(const auto& x:cells) {
    if(!ids.insert(x.id).second || !(0<=x.r&&x.r<n&&0<=x.c&&x.c<m&&0<x.h&&x.h<=n-x.r&&0<x.w&&x.w<=m-x.c))
      return "invalid_record";
  }
  std::vector<std::string> order;
  for(int r=0;r<n;++r) for(int c=0;c<m;++c) {
    int count=0;
    std::string owner;
    for(const auto& x:cells) if(x.r<=r&&r<x.r+x.h&&x.c<=c&&c<x.c+x.w) {
      ++count;owner=x.id;
    }
    if(count!=1) return "invalid_grid";
    if(mode=="repeat") order.push_back(owner);
  }
  if(mode!="repeat") {
    if(mode!="input_order") std::sort(cells.begin(),cells.end(),[](const Cell& a,const Cell& b) {
      return std::tie(a.r,a.c)<std::tie(b.r,b.c);
    });
    std::set<std::string> texts;
    for(const auto& x:cells) if(mode!="dedup_text" || texts.insert(x.text).second) order.push_back(x.id);
  }
  std::string out;
  for(const auto& id:order) { if(!out.empty()) out+=',';out+=id; }
  return out;
}
int main(int argc,char** argv) {
  const std::string mode=argc>1?argv[1]:"good";
  std::ifstream in("cells.txt");
  if(!in) return 2;
  int i=-1;
  for(std::string l;std::getline(in,l);) {
    ++i;
    if(!l.empty()&&l.front()=='#') continue;
    std::istringstream line(l);std::string dims,raw,want;
    if(!std::getline(line,dims,'|')||!std::getline(line,raw,'|')||!(line>>want)) return 2;
    std::istringstream dim(dims);
    int n,m;
    if(!(dim>>n>>m)) return 2;
    std::istringstream rows(raw);
    std::vector<Cell> cells;
    for(std::string row;std::getline(rows,row,',');) {
      std::replace(row.begin(),row.end(),':',' ');
      std::istringstream item(row);
      Cell x;
      if(!(item>>x.id>>x.text>>x.r>>x.c>>x.h>>x.w)) return 2;
      cells.push_back(x);
    }
    const auto got=solve(n,m,cells,mode);
    if(got!=want) {std::cerr<<"vector "<<i<<'\n';return 1;}
    std::cout<<i<<' '<<got<<'\n';
  }
}

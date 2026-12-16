#include <algorithm>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <set>
#include <vector>
using Seq=std::vector<int>;
int cls(int c) { return c==0x327?202:c==0x301||c==0x30A?230:0; }
Seq key(const std::string& field,const std::string& mode) {
  std::istringstream src(field);
  Seq out;
  for (std::string t; std::getline(src,t,',');) {
    std::size_t used=0;
    int c=std::stoi(t,&used,16);
    if (used!=t.size()) throw std::invalid_argument("token");
    if (!((c>=65&&c<=90)||(c>=97&&c<=122)||cls(c)||c==0xE9||c==0xC5||c==0xFF21))
      throw std::invalid_argument("profile");
    if (mode=="compat"&&c==0xFF21) c=65;
    if (mode!="raw"&&c==0xE9) { out.push_back(101); c=0x301; }
    if (mode!="raw"&&c==0xC5) { out.push_back(65); c=0x30A; }
    out.push_back(c);
  }
  if (mode=="raw") return out;
  for (std::size_t i=1;i<out.size();++i) {
    for (std::size_t j=i;j>0&&cls(out[j])&&cls(out[j-1])>cls(out[j]);--j)
      std::swap(out[j],out[j-1]);
  }
  return out; // finite profile's NFD witnesses; equality only, never emits NFC names
}
int main(int argc,char** argv) {
  const std::string mode=argc>1?argv[1]:"good";
  std::ifstream in("pairs.txt");
  if(!in) return 2;
  int i=0;
  for (std::string l;std::getline(in,l);) {
    ++i;
    std::istringstream row(l);
    std::string ref,p,q;
    if (!(row>>ref>>p>>q)) return 2;
    std::string out;
    try { out=key(p,mode)==key(q,mode)?"same":"distinct"; }
    catch(const std::invalid_argument&) { out="invalid"; }
    if(out!=ref) {std::cerr<<"vector "<<i<<'\n';return 1;}
    std::cout<<i<<' '<<out<<'\n';
  }
  std::ifstream ledger("ledger.txt");
  if(!ledger) return 2;
  std::set<std::string> ids;
  std::set<std::pair<std::string,Seq>> names;
  i=0;
  for (std::string l;std::getline(ledger,l);) {
    ++i;
    std::istringstream row(l);
    std::string ref,id,ns,raw,out;
    if (!(row>>ref>>id>>ns>>raw)) return 2;
    try {
      auto record=std::make_pair(ns,key(raw,mode));
      if(ids.count(id)) out="id_conflict";
      else if(names.count(record)) out="collision";
      else { ids.insert(id); names.insert(record); out="add"; }
    } catch(const std::invalid_argument&) { out="invalid"; }
    if(out!=ref) {std::cerr<<"vector ledger "<<i<<'\n';return 1;}
    std::cout<<"ledger "<<i<<' '<<out<<'\n';
  }
}

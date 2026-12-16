#include <algorithm>
#include <array>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using Raw = std::vector<std::pair<std::string,std::string>>;
using Words = std::vector<std::string>;

Words members(const std::string& s) {
    Words out;
    std::size_t begin=0;
    for(std::size_t i=0;i<=s.size();++i) {
        if(i==s.size() || s[i]==',') {
            if(i==begin) throw std::invalid_argument("empty");
            out.push_back(s.substr(begin,i-begin));
            begin=i+1;
        }
    }
    return out;
}
struct Record {
    std::string id,state;
    Words steps,tags;
};
Record validate(const Raw& row) {
    const std::array<std::string,4> keys{"id","state","steps","tags"};
    if(row.size()!=keys.size()) throw std::invalid_argument("arity");
    auto get=[&](const std::string& key) {
        std::string result;
        int count=0;
        for(const auto& [k,v]:row)
            if(k==key) { result=v; ++count; }
        if(count!=1) throw std::invalid_argument("key");
        return result;
    };
    Record r{get("id"),get("state"),members(get("steps")),members(get("tags"))};
    if(r.id.empty() || (r.state!="ready" && r.state!="hold"))
        throw std::invalid_argument("value");
    for(const auto& t:r.tags)
        if(std::count(r.tags.begin(),r.tags.end(),t)!=1) throw std::invalid_argument("tag");
    return r;
}
std::string compare(const Raw& a,const Raw& b) {
    try {
        auto x=validate(a), y=validate(b);
        if(x.id!=y.id) return "different-id";
        if(x.state!=y.state || x.steps!=y.steps || x.tags.size()!=y.tags.size())
            return "different";
        for(const auto& tag:x.tags)
            if(std::find(y.tags.begin(),y.tags.end(),tag)==y.tags.end()) return "different";
        return "equal";
    } catch(const std::invalid_argument&) { return "invalid"; }
}
void check(const std::string& name,const Raw& base,const Raw& changed,const std::string& expected) {
    auto actual=compare(base,changed);
    if(actual!=expected) throw std::runtime_error(name+":"+actual);
    std::cout<<name<<" "<<actual<<"\n";
}
int main() {
    const Raw base{{"id","A"},{"steps","scan,read,scan"},{"tags","blue,amber"},{"state","ready"}};
    auto check_edit=[&](const std::string& name,std::size_t index,const std::string& val,const std::string& expected){
        auto other=base; other[index].second=val;
        check(name,base,other,expected);
    };
    check("identity",base,base,"equal");
    check("key-order",base,Raw(base.rbegin(),base.rend()),"equal");
    check_edit("tag-order",2,"amber,blue","equal");
    check_edit("step-order",1,"read,scan,scan","different");
    check_edit("step-multiplicity",1,"scan,read","different");
    check_edit("tag-member",2,"blue,red","different");
    check_edit("state",3,"hold","different");
    check_edit("other-id",0,"B","different-id");
    auto dup=base; dup.push_back({"state","ready"});
    check("duplicate-key",base,dup,"invalid");
    check_edit("duplicate-tag",2,"blue,blue","invalid");
    auto missing=base; missing.pop_back(); check("missing-state",base,missing,"invalid");
    auto extra=base; extra.push_back({"extra","note"}); check("unknown-key",base,extra,"invalid");
    check_edit("empty-step",1,"scan,","invalid");
    check_edit("unknown-state",3,"new","invalid");
    auto invalid=base; invalid.back().second="new";
    check("invalid-is-not-reflexive",invalid,invalid,"invalid");
    auto combined=base; combined[2].second="amber,blue";
    std::reverse(combined.begin(),combined.end()); check("combined-reorder",base,combined,"equal");
    missing.front().second="B"; check("invalid-precedes-mismatch",base,missing,"invalid");
}

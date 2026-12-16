#include <algorithm>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
using Text=std::string;
using List=std::vector<Text>;
using Catalog=std::vector<std::pair<Text,Text>>;
bool asciiLetter(char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z');}
Text fold(Text s){for(char& c:s) if(c>='A'&&c<='Z') c=static_cast<char>(c-'A'+'a'); return s;}
bool syntax(const Text& s){
    size_t start=0, n=0;
    while(true){
        size_t stop=s.find('-',start);
        if(stop==Text::npos) stop=s.size();
        size_t len=stop-start;
        if(len<(n==0?2u:1u)||len>8) return false;
        for(size_t i=start;i<stop;++i) if(!asciiLetter(s[i]) && (n==0||s[i]<'0'||s[i]>'9')) return false;
        if(stop==s.size()) return true;
        start=stop+1; ++n;
    }
}
Text lookup(const List& requested,const Catalog& source,const Text& fallback){
    std::map<Text,Text> assets;
    for(const auto& row:source) if(!assets.emplace(fold(row.first),row.second).second) throw std::invalid_argument("collision");
    for(Text tag:requested){
        if(tag=="*") continue;
        if(!syntax(tag)) throw std::invalid_argument("syntax");
        tag=fold(tag);
        while(!tag.empty()){
            auto found=assets.find(tag);
            if(found!=assets.end()) return tag+" "+found->second+" matched";
            auto cut=tag.rfind('-');
            if(cut==Text::npos) break;
            tag.resize(cut);
            while((cut=tag.rfind('-'))!=Text::npos && cut+2==tag.size()) tag.resize(cut);
        }
    }
    return "- "+fallback+" default";
}
int main(){
    Catalog cat{{"zh","a"},{"zh-Hant","b"},{"zh-Hant-TW","c"},{"en","d"},{"de","e"}};
    const std::vector<std::pair<List,Text>> tests{
       {{"ZH-hant-tw"},"zh-hant-tw c matched"},{{"zh-Hant-HK","en"},"zh-hant b matched"},
       {{"zh-Hans-CN"},"zh a matched"},{{"de-DE-x-goethe"},"de e matched"},
       {{"*","en"},"en d matched"},{{"fr","*"},"- none default"},
       {{"fr","de-DE","en"},"de e matched"},{List{},"- none default"}};
    for(const auto& test:tests){
        Text out=lookup(test.first,cat,"none");
        if(out!=test.second) throw std::logic_error(out);
        std::cout<<out<<'\n';
    }
    const std::vector<std::pair<List,Catalog>> bad{{{"zh_Hant"},cat},{{"en"},{{"en","x"},{"EN","y"}}}};
    for(const auto& test:bad){
        try{lookup(test.first,test.second,"none");}
        catch(const std::invalid_argument&){std::cout<<"rejected\n";continue;}
        throw std::logic_error("accepted invalid input");
    }
}

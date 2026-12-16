#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
std::string model(int n,int p,int d,int a,int b,const std::string& mode) {
  if(!(0<n&&n<=128&&0<=p&&p<=n&&0<=d&&d<=128&&0<=a&&a<b&&b<=n))
    return "invalid";
  std::string result;
  int begin=-1;
  for(int y=0;y<=n+d;++y) {
    int src=-1;
    if (y<n+d) {
      if (mode=="shift_all"&&d) src=y-d;
      else if (y<p) src=y;
      else if (y>=p+d) src=y-d;
    }
    bool has=a<=src&&src<b;
    if(y>=p&&y<p+d) {
      if (mode=="hold"&&a<p&&p<b) has=true;
      if (mode=="left_start"&&a==p) has=true;
    }
    if(has&&begin<0) begin=y;
    if(!has&&begin>=0) {
      if(!result.empty()) result+=',';
      result+=std::to_string(begin)+':'+std::to_string(y);
      begin=-1;
    }
  }
  return result;
}
int main(int argc,char** argv) {
  const std::string mode=argc>1?argv[1]:"good";
  std::ifstream in("timeline.txt");
  if(!in) return 2;
  int i=-1;
  for(std::string line;std::getline(in,line);) {
    ++i;
    if(!line.empty()&&line[0]=='#') continue;
    std::istringstream row(line);
    int n,p,d,a,b;std::string want,ex;
    if(!(row>>n>>p>>d>>a>>b>>want)||row>>ex) return 2;
    const auto got=model(n,p,d,a,b,mode);
    if(got!=want) {std::cerr<<"vector "<<i<<'\n';return 1;}
    std::cout<<i<<' '<<got<<'\n';
  }
}

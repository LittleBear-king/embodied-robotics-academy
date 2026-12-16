#include <iostream>
#include <optional>
#include <string>
#include <vector>
using namespace std;
string plan(int n, optional<int> input, string cmd, bool fault = false) {
    if (cmd != "read" && cmd != "next" && cmd != "prev") return "INVALID";
    if (n < 0) return "INVALID";
    if (n == 0) {
        if (input) return "INVALID";
        return fault ? "PAGE|1/1|1|filter,heading" : "EMPTY|0|none|filter";
    }
    if (!input || *input < 1 || *input > n) return "INVALID";
    int p = *input;
    string focus = "filter";
    if (cmd == "prev") {
        if (p == 1) return "BOUNDARY";
        --p; focus = "heading";
    }
    if (cmd == "next") {
        if (p == n) return "BOUNDARY";
        ++p; focus = "heading";
    }
    string plan;
    if (!fault) {
        plan = "filter,heading";
        if (p != 1) plan += ",prev";
        if (p != n) plan += ",next";
    } else {
        if (p != n) plan += "next,";
        if (p != 1) plan += "prev,";
        plan += "heading,filter";
    }
    return "PAGE|" + to_string(p) + "/" + to_string(n) + "|" + focus + "|" + plan;
}
struct Case { int n; optional<int> p; string cmd, value; };
int main(){
    vector<Case> cases{
        {0,{}, "read","EMPTY|0|none|filter"},
        {0,{}, "next","EMPTY|0|none|filter"},
        {0,1,"read","INVALID"},
        {1,{},"read","INVALID"},
        {-1,{},"read","INVALID"},
        {2,3,"read","INVALID"},
        {2,1,"bad","INVALID"},
        {1,1,"read","PAGE|1/1|filter|filter,heading"},
        {3,1,"read","PAGE|1/3|filter|filter,heading,next"},
        {3,1,"prev","BOUNDARY"},
        {3,1,"next","PAGE|2/3|heading|filter,heading,prev,next"},
        {3,2,"next","PAGE|3/3|heading|filter,heading,prev"},
        {3,3,"next","BOUNDARY"},
        {3,3,"prev","PAGE|2/3|heading|filter,heading,prev,next"},
    };
    for (size_t i=0; i<cases.size(); ++i) {
        const auto &c=cases.at(i);
        const auto actual=plan(c.n,c.p,c.cmd);
        if(actual!=c.value){cerr << "case failed: " << i << '\n';return 1;}
        cout << i << ':' << actual << '\n';
    }
    for (size_t i:{0,10}) {
        const auto &c=cases.at(i);
        if(plan(c.n,c.p,c.cmd,true)==c.value)return 2;
    }
    cout<<"negative:empty-alias,reverse-order\n";
}

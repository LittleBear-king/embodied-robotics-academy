#include <algorithm>
#include <cstdint>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>

using I = std::int64_t;
using Counts = std::set<I>;

Counts inverse(I d, I q, I cap) {
    if (d < 1 || d > 10000000 || q < 0 || q > 1000 || cap < 0 || cap > 100)
        throw std::range_error("fixture domain");
    auto accept = [=](I n) {
        const I u = 2 * n * 1000000;
        const I low = (2*q-1)*d, high = (2*q+1)*d;
        return (low < u && u < high) || (q % 2 == 0 && (u == low || u == high));
    };
    Counts out;
    for (I n = cap; n >= 0; --n)
        if (accept(n)) out.insert(n);
    return out;
}

void show(const std::string& label, const Counts& c) {
    std::cout << label << '=';
    if (c.empty()) std::cout << '-';
    else for (auto i = c.begin(); i != c.end(); ++i)
        std::cout << (i == c.begin() ? "" : ",") << *i;
    std::cout << '\n';
}

Counts intersect(const Counts& a, const Counts& b) {
    Counts c;
    for (I x : a) if (b.count(x)) c.insert(x);
    return c;
}

int main() {
    const auto a = inverse(2000000,2,20), b = inverse(2000000,3,20);
    Counts pool;
    for (I x : a) for (I y : b) pool.insert(x+y);
    show("even",a); show("odd",b);
    show("impossible",inverse(500000,1,20));
    show("zero",inverse(2000000,0,20));
    show("pool",pool);
    show("narrow",intersect(pool,inverse(4000000,3,20)));
    show("bad_total",intersect(pool,inverse(4000000,5,20)));
    constexpr I second = 1000000, millisecond = 1000;
    const bool units = inverse(2*second,2,20) == inverse(2000*millisecond,2,20);
    std::cout << "unit_equivalent=" << (units ? "yes" : "no") << '\n';
    try { (void)inverse(11*second,2,20); }
    catch (const std::range_error&) { std::cout << "unsafe_rejected=yes\n"; return 0; }
    return 1;
}

#include <array>
#include <cmath>
#include <exception>
#include <iostream>
#include <stdexcept>

namespace {
using Vec = std::array<double, 3>;
using Mat = std::array<Vec, 3>;
constexpr double pi = 3.14159265358979323846;
constexpr double eps = 1e-10;
constexpr Vec ex{1, 0, 0}, ey{0, 1, 0};
constexpr Vec origin{20, 30, 0}, pivot{10, 0, 0}, marker{0, 0, -40};
constexpr Mat rz{{{0, -1, 0}, {1, 0, 0}, {0, 0, 1}}};

Vec add(Vec a, Vec b) { return {a[0]+b[0], a[1]+b[1], a[2]+b[2]}; }
Vec scale(Vec v, double a) { return {a*v[0], a*v[1], a*v[2]}; }
Vec sub(Vec a, Vec b) { return add(a, scale(b, -1)); }
double dot(Vec a, Vec b) { return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
Vec cross(Vec a, Vec b) {
    return {a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]};
}
double norm(Vec a) { return std::sqrt(dot(a, a)); }
Vec apply(Mat r, Vec a) { return {dot(r[0], a), dot(r[1], a), dot(r[2], a)}; }
double det(Mat r) { return dot(r[0], cross(r[1], r[2])); }
bool orthogonal(Mat r) {
    for (unsigned i=0; i<3; ++i)
        for (unsigned j=0; j<3; ++j)
            if (!(std::abs(dot(r[i],r[j])-(i==j ? 1.0 : 0.0)) < eps)) return false;
    return true;
}
bool near(Vec a, Vec b, double tolerance=eps) { return norm(sub(a,b)) < tolerance; }
Vec forward(double deg, Vec axis=ex, Vec mark=marker) {
    const double angle=deg*pi/180, c=std::cos(angle), s=std::sin(angle);
    // Explicit cardinal-axis matrices, independent of the Python Rodrigues formula.
    const Mat rx{{{1, 0, 0}, {0, c, -s}, {0, s, c}}};
    const Mat ry{{{c, 0, s}, {0, 1, 0}, {-s, 0, c}}};
    if (axis != ex && axis != ey) throw std::invalid_argument("fixture axis must be X or Y");
    return add(origin,apply(rz,add(pivot,apply(axis == ex ? rx : ry,mark))));
}
void check(bool ok, const char* label) {
    if (!ok) throw std::runtime_error(label);
    std::cout << "PASS " << label << '\n';
}
}  // namespace

int main() try {
    const Vec minus=forward(-10), zero=forward(0), plus=forward(10);
    const Vec center=add(origin,apply(rz,pivot));
    constexpr double rounded_mm=1e-6;
    check(near(minus,{26.945927,40,-39.392310},rounded_mm) &&
          near(zero,{20,40,-40},rounded_mm) &&
          near(plus,{13.054073,40,-39.392310},rounded_mm),"three_pose_witness");
    const Vec copied=forward(10,ey);
    const double delta=norm(sub(plus,copied));
    check(near(apply(rz,ex),ey) && near(copied,{20,33.054073,-39.392310},rounded_mm) &&
          delta>9.82 && delta<9.83,"world_axis_copied_as_local_is_detected");
    check(near(forward(0,ey),zero),"zero_pose_alone_misses_wrong_axis");
    const Vec on_axis=scale(ex,25);
    check(near(forward(10,ex,on_axis),forward(-10,ex,on_axis)),
          "on_axis_mark_misses_joint_motion");
    check(orthogonal(rz) && std::abs(det(rz)-1)<eps,"proper_rotation");
    Mat reflected=rz;
    reflected[0]=scale(reflected[0],-1);
    check(orthogonal(reflected) && std::abs(det(reflected)+1)<eps,
          "orthogonal_mirror_has_wrong_handedness");
    double r1=norm(sub(plus,center)), r2=norm(sub(minus,center));
    check(std::abs(r1-40)<eps && std::abs(r2-40)<eps &&
          std::abs(plus[0]+minus[0]-2*center[0])<eps &&
          std::abs(plus[2]-minus[2])<eps,"radius_and_symmetric_sweep");
    const Vec plus_m=scale(plus,0.001), center_m=scale(center,0.001);
    check(std::abs(norm(sub(plus_m,center_m))-0.04)<eps &&
          !near(plus_m,plus,0.001),"millimetres_read_as_metres_are_detected");
    return 0;
} catch (const std::exception& e) {
    std::cerr << "FAIL " << e.what() << '\n';
    return 1;
}

# LMT-R01 离线实验

运行 `bash verify.sh`。依赖 Python 3、支持 C++17 的编译器及常见 Unix 命令。三元组依次表示候选、基线、参考真值。Python 的 None、C++ 的 -1 不是标签。输出 possible 是排序后的差分子集合，统一除以同行的 N。Python 算闭式界及离散点，C++ 枚举所有完整标签赋值。脚本比较每种语言的常规与优化输出。

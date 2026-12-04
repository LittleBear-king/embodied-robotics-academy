# RB001 离线验收练习

输入为解析合成样本，不是仿真器积分、实机传感器或训练结果。配套正文： [RB001](../RB001-小鸭与四足的步态任务合同.md)。Python 3.8 或更高，仅标准库。

在本目录运行：

~~~sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
python3 walk.py score traces/duck_nominal.csv
d=$(mktemp -d)
python3 walk.py make "$d"
diff -qr traces "$d"
~~~

traces 中 14 份 CSV（小鸭、四足各 7 份），每份 101 个实样本行加表头。双向复算时不要覆盖旧目录。每一条记录以 version 固定合同版本，以 form 说明观测足的集合；time_s 是距窗口原点秒数，pose_stamp_s 是同钟源位姿时间；cmd_mps 是任务接受值。x_m、y_m 是地面坐标系内躯干位置，roll_rad 是相对水平的横滚角；touch_ 前缀是布尔接触，foot_x_m_ 前缀是支撑标记的世界前向坐标。代码不接受任意格式的现场数据；实际读入前需要有独立来源和映射记录。

预期两种形态的 nominal 通过；stand、backward、skate、fall 失败；stale 报证据不足；interrupted 报任务不适用。这些英语是场景短名，fall 专指合成倾角突峰而非已观测的实机摔倒。为避免误读，程序的退出码不代表身体性能，使用输出中的 verdict。

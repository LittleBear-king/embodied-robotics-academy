# 仿生脸时间和标签工坊：不要把主机收帧当曝光

在合成输入上重现两版 FaceOS 日志字段不同的语义。这里不是万字正式课，不算课数，不调用相机、舵机，不触碰真实训练样本。

运行 `python3 -B timeline.py` 对照[预期输出](预期结果.json)；运行 `python3 -B -m unittest -q` 检查六项回归。输入分成两批，第一批只有 A，第二批有 B、C、D；两版同样选择 A、D。默认版按推理次数编号，结果 1、2；ROS 2 交接版按完整管道帧计数，结果 1、4。编号不同不证明相机发生不同幅度的丢帧。原实现每隔一段时间才打印一次，日志条目更少也另有原因。实验只借用源码字段语义，未启动 FaceOS。

D 帧在主机相对时间 1000 ms 收到，1014 ms 开始推理，1016 ms 完成 RGB 转换，1020 ms 完成结果，所以出现三种合法的相减：1020−1016＝4 ms、1020−1014＝6 ms、1020−1000＝20 ms。比较性能要先锁定同样的起止点。注意第三项也不是端到端光子延迟，它不含曝光到主机收到图像的时间。

为一帧打姿态标签时，不使用指令时间作为实物到位时间。给相机真实曝光建立同一时基下的可能区间，再要求独立舵机反馈支持的稳定时间覆盖整个区间。如果快门区间跨过两个姿态、时钟没有校准或只有收帧时间，就保留拒标。实验中的两个姿态证据区间是虚构的，真实舵机反馈也需要先核对测量延时、数据新鲜度和关节几何映射。后续可以把曝光、主机收帧、推理开始结束、执行器读回数据的物理采样时间和到达时间全部独立记录。

源码回查：[默认版采样与日志](https://github.com/LittleBear-king/faceos_jocker/blob/3b9b1b8df091dbb6b022cd1f62afae7e6fc83efe/apps/face-perception/main.cpp#L224-L287) · [ROS 2 版取最新帧](https://github.com/LittleBear-king/faceos_jocker/blob/2b4dbec31d657afa9c491fb494122794a32fa4e1/apps/face-perception/latest_camera_capture.cpp#L56-L72) · [ROS 2 版推理起点](https://github.com/LittleBear-king/faceos_jocker/blob/2b4dbec31d657afa9c491fb494122794a32fa4e1/apps/face-perception/main.cpp#L185-L215)。前述源码对应固定版本，不等于当前安装程序。先核对正在执行的二进制指纹与构建版本，再应用本课解释历史数据。

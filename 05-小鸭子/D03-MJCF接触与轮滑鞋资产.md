# D03｜MJCF 接触与轮滑鞋资产：仿真能用的网格，能否用来造零件？

**预计 3–4 小时。** 先读 D01。你会找到专用轮滑场景，分清零件几何、模型装配、接触参数和制造图纸，写一张可追溯的重建尺寸表。必做实验只用 Python 标准库，不安装训练环境或接设备。课中路径包含区分大小写的文件名；请先认准项目与版本。

## 一、这次到底找到了什么？

在用户的 duck-rl-lab 和 LuwuDynamics 的 xgoduck_rl，轮滑用资产不只在普通 xgoduck 目录。另有专门的 `src/mjlab_microduck/robot/xgoduck_roller/`，包含 `scene.xml`、`robot.xml`、带间隙模型的 `robot_backlash.xml`、对应任务的 `robot_standup_swizzle.xml` 及其 `assets/`。这次核对了两个仓库当时的主分支 Git 文件树，接口返回完整而未截断，均未找到被跟踪的 STEP 或 STP 文件。Pollen MicroDuck 训练仓库的核对版本同样未发现被跟踪的 STEP 或 STP。该结论只覆盖所检查的三个主分支快照，不包括所有分支、发行附件、未公开的原作者 CAD 和你电脑里未提交的文件。

可以先开[你的仓库对应版本的轮滑目录](https://github.com/LittleBear-king/duck-rl-lab/tree/bbefb033cd32dbf9de995f8ed4e5318f524d542d/src/mjlab_microduck/robot/xgoduck_roller)；若需公共上游则看[Luwu 对应轮滑场景](https://github.com/LuwuDynamics/xgoduck_rl/blob/a4c78aacd5eaa724cf246fe12d24bfe1e837fa50/src/mjlab_microduck/robot/xgoduck_roller/scene.xml)或[装配模型](https://github.com/LuwuDynamics/xgoduck_rl/blob/a4c78aacd5eaa724cf246fe12d24bfe1e837fa50/src/mjlab_microduck/robot/xgoduck_roller/robot.xml)。四个轮网格分别为 [左前轮](https://raw.githubusercontent.com/LuwuDynamics/xgoduck_rl/a4c78aacd5eaa724cf246fe12d24bfe1e837fa50/src/mjlab_microduck/robot/xgoduck_roller/assets/left_front_tire.STL)、[左后轮](https://raw.githubusercontent.com/LuwuDynamics/xgoduck_rl/a4c78aacd5eaa724cf246fe12d24bfe1e837fa50/src/mjlab_microduck/robot/xgoduck_roller/assets/left_rear_tire.STL)、[右前轮](https://raw.githubusercontent.com/LuwuDynamics/xgoduck_rl/a4c78aacd5eaa724cf246fe12d24bfe1e837fa50/src/mjlab_microduck/robot/xgoduck_roller/assets/right_front_tire.STL)、[右后轮](https://raw.githubusercontent.com/LuwuDynamics/xgoduck_rl/a4c78aacd5eaa724cf246fe12d24bfe1e837fa50/src/mjlab_microduck/robot/xgoduck_roller/assets/right_rear_tire.STL)，同一目录还有左右脚踝 STL。四个文件存在不代表四种实物不可互换，也不表示存在一个叫轮滑鞋总装 STEP 的文件。要跑场景，不应只下载单个 XML，场景包含机器人定义，机器人定义又引用网格。

Pollen MicroDuck 是另一套资产，有 [roller_blade.stl](https://raw.githubusercontent.com/pollen-robotics/microduck_rl/1e79c29c97d8b38aee9eefde77a545860ba7658e/src/mjlab_microduck/robot/microduck/assets/roller_blade.stl)、[tire.stl](https://raw.githubusercontent.com/pollen-robotics/microduck_rl/1e79c29c97d8b38aee9eefde77a545860ba7658e/src/mjlab_microduck/robot/microduck/assets/tire.stl)和 [scene_rollers.xml](https://github.com/pollen-robotics/microduck_rl/blob/1e79c29c97d8b38aee9eefde77a545860ba7658e/src/mjlab_microduck/robot/microduck/scene_rollers.xml)。同目录的 [roller_blade.part](https://github.com/pollen-robotics/microduck_rl/blob/1e79c29c97d8b38aee9eefde77a545860ba7658e/src/mjlab_microduck/robot/microduck/assets/roller_blade.part) 实际是短 JSON，包含文档和元素等标识，并不含可直接打开的几何数据。它可以提供寻找对应 Onshape 版本的线索，实际权限与可导出性未验证。不要把 Pollen 的支架几何直接装到 XgoDuck 或立创套件上。

## 二、从空目录走到虚拟场景

第一步，建一个独立学习目录，使原仓库和设备配置保持不变。已有本地克隆时，用 `git rev-parse HEAD` 记录版本，用 `git ls-tree -r --name-only HEAD` 列跟踪清单，检索 `xgoduck_roller` 及 STEP 扩展名。旧克隆可能与本文记录不同；没有克隆时可从上面的上游提交页面下载对应文件树，保留目录结构与授权信息。只为看形状也可单独下载 STL；完整模型解析至少保留场景、装配和 assets 的相对关系。

第二步，用文本编辑器从场景开始。XgoDuck 的该场景包含 `robot.xml`，自己定义地面。机器人文件通过编译配置指定网格目录，轮网格在资产部分有逻辑名，在部件里再被视觉和碰撞几何引用。关节属于部件，并不只属于 STL 文件。打开一个网格后看到圆盘，只能确认它的表面片段，不能看到该轴怎么运动。对照有间隙和无间隙版本时，应从原任务引用的资产路径开始记录，不要为了“更完整”混拼文件。XML 若引用脚本、插件或未知子文件，先检查相对路径和来源，不执行不认识的训练脚本。

第三步，若当前电脑已有匹配的 MuJoCo Python 环境，可以在不打开桌面窗口的情况下，从学习副本的场景绝对路径创建模型和数据，先调用 `mj_forward` 查看模型是否完成初始计算。这个步骤不训练且不需要真机输出；已有窗口应只在自己要审阅时打开。环境未装也不影响本课，用后面的文本检查练习替代。仿真成功解析只证明文件与解析器能配合，不能替代任何轴向和接触验收。找不到网格时先查文件大小、路径大小写和下载是否得到的是网页或 Git LFS 指针；不要对着找不到文件的提示盲改编译器搜索范围。

## 三、接触模型怎样影响“会不会滑”？

视觉几何负责显示轮子轮廓；碰撞几何用来求与地面约束的接触。一个轮子看起来贴地，仍可能没有有效碰撞对，或者轮轴方向被反放。以 XgoDuck 装配中的轮子为例，其视觉和碰撞可以引用同一个网格，但碰撞处另有接触参数，轮轴在部件坐标内声明。用刀锋造型近似实际脚垫时，改变其中一个可见网格并不自动说明动力学对了。MuJoCo 的网格碰撞通常使用凸几何或凸包界面，不应假设所有凹槽都会成为接触面。先隔离一只轮与地面，检查几何坐标、轴向、接触筛选和关节运动方向，再恢复整机。

几何约束上，一条无滑滚动的理想关系是 v=ωr。半径若取虚构的二十毫米，角速度三弧度每秒，在纯滚动条件下得到每秒六十毫米。这不是轮滑鞋的实测速度；若出现偏航、滑移或接触脱开则不适用。摩擦中的滑动、扭转与滚动并非同一概念，实际纳入哪些约束还受接触维度影响。给两个方向随手填同一个较大系数，可能让地面表现得像粘牢，或者掩盖轴未能自由旋转的问题。观察空中轮子和负载接触轮子的差异，记录关节角速度、地面接触和基座速度，而非只看录屏是否前进。

## 四、从网格重建 FreeCAD，不是把文件另存为

可编辑重建需要从功能基准开始。定义脚踝安装平面与前向轴，确定轮轴线到安装平面的退距，再确认前后轮间距、轴线平行性、轮宽与叉架内宽。两个轮体在 XgoDuck 某侧父坐标的平移分量相差六十五毫米，只能当作该装配模型坐标的线索；应结合轴线方向和网格原点核对，不能当作实际孔距公差。STL 本身不声明长度单位，先借已知尺寸或导出设置确认缩放。螺孔、轴承座、沉孔、倒角与打印间隙须分别列名，不能靠低精度网格猜精加工尺寸。若原始部件已无法拿到，至少需要卡尺实测外形、找标准轴承图纸和厂家轮轴规格，给关键尺寸明确来源与不确定度。

FreeCAD 中可导入网格作为参考，不把它参与参数表驱动。先做安装面和轴线基准，做全约束草图，再用拉伸、开孔和镜像建形；把横向净宽、轴距和安装孔距设为可修改参数。 用虚拟装配检查螺丝工具是否有空间、轮子是否干涉、至少一个代表性极限姿态是否碰到脚踝结构。三角网格即使成功转换成可保存的 STEP，通常也只是很多平面片的封装，不具备原始参数历史和制造公差。实际制作之前另做试配、承载和失效分析。现在的交付证据是仿真资产索引和重建路径，不是安全制造许可。

再做一次装配模型与实物的交叉检查。比如虚拟脚踝上两块对称的侧板看似完全一样，但实际安装孔可能一个是螺钉通孔，一个是螺母定位槽。别因为几何接近就把它们合并成单一打印件。将关键尺寸分为外观参考、适配依赖和承载依赖三组；只用网格得到的长度最多先列外观参考。对于轴承安装，补记内外圈哪一侧定位、轴向限位如何实现、实际拆卸需要多少空间。若测量对象尚未拿到，先把几个可能的尺寸变量保留为未定，不虚构免印验证的证据。最后只用纸面参数表就可以通过本课，不需要购买轴承或打印配件。

## 五、离线实操与验收

这个例子拿两段教学 XML 模拟资源结构。它不加载外部文件、不处理机器人，也不把 XML 当作可信代码执行；目的是练习从场景到装配再到网格。假文件名仅用于演示。

```python
from pathlib import PurePosixPath as P
import xml.etree.ElementTree as ET

scene = ET.fromstring('<mujoco><include file="robot.xml"/></mujoco>')
robot = ET.fromstring('''<mujoco><compiler meshdir="assets"/>
  <asset><mesh name="wheel" file="left_front_tire.STL"/></asset>
  <worldbody><geom type="mesh" mesh="wheel"/></worldbody>
</mujoco>''')
manifest = {P("robot.xml"), P("assets/left_front_tire.STL")}
include = P(scene.find("include").attrib["file"])
meshdir = P(robot.find("compiler").attrib["meshdir"])
mesh = robot.find("asset/mesh")
mesh_path = meshdir / mesh.attrib["file"]
assert include in manifest
assert mesh_path in manifest and mesh_path.with_suffix(".stl") not in manifest
assert robot.find("worldbody/geom").attrib["mesh"] == mesh.attrib["name"]
print("required:", include, mesh_path)
```

运行结果应显示两个相对路径。故意将清单内后缀改为小写，预期断言失败；这是路径核查，不是碰撞正确性证明。进一步写一张自己的四列表，填部件、文件、可直接使用的用途、加工前还缺的尺寸，至少核对一处父子坐标和个别片段的长度量纲。若无已克隆源码，用上面两个固定提交的页面手工完成。正式工具应拒绝越出学习目录的引用，并对递归包含进行循环检查；课堂片段只处理内嵌示例。

## 六、自测与参考

**场景 XML 里没有轮子，是否表示没有轮滑？** 不一定，它可以通过包含文件引入机器人，部件与网格定义另存在被包含文件内。

**轮网格能不能直接作为机械加工依据？** 只能提供表面近似和量测线索。轴孔尺寸、公差、材料、扭矩及接口需要实物或制造资料证明。

**下一课的起点是什么？** 从网格回到实物动作坐标，先定义可测零位、轴方向和范围，不用调摩擦掩盖硬件映射错误。

参考：[MuJoCo XML reference](https://mujoco.readthedocs.io/en/stable/XMLreference.html)查网格、关节与接触；[MuJoCo Collision Detection](https://mujoco.readthedocs.io/en/stable/computation/index.html#collision-detection)区分渲染与凸碰撞；[Modern Robotics 课程视频与教材](https://modernrobotics.northwestern.edu/nu-gm-book-resource/)复习坐标和约束。

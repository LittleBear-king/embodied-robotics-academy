# M11｜VLA 动作合同与回退：把候选动作和执行权限分开

## 这一课的边界

视觉语言动作模型把图像、语言和有时还包括机器人自身状态当成输入，输出预测的动作记号、动作向量或动作块。训练路线有很大差异；本课程讨论输出如何接入系统，而不拿某一种结构代表全部。与语言模型输出一段说明不同，动作接口上的一个单位错误可能使实际机器人越过边界。理解模型之前先建立动作合同：动作数值的清单、坐标和单位是什么，谁允许执行，过期或失败时怎么办。练习只审核假想二维归一化数据，不写真实驱动，接收通过也不触发任何实体移动。

文本“把它向左一点”无法直接当作控制命令：左可能是相机坐标中的左、机体坐标中的左或世界坐标中的左。若相机相对机体转了九十度，三者不是同一方向。动作合同还要写是位置目标、当前点增量、速度还是关节力矩，不得只写两个浮点数而无含义。即使全采用米与秒，速度在每控制周期转成位移时仍需乘以周期。一个程序如果把目标位置当增量，将每帧同一数值累加，可能第一帧正常，之后误差越来越大。坐标、比例和符号应由独立且版本化的适配层处理，不能依靠模型根据文本猜测。

## 动作块、时间和过期

动作块是在一次推理中预测多个未来步骤。好处是减少重复推理开销或提供时间连续性，代价是后半段动作基于更早的观察，障碍、姿态或场景改变后可能已经不适用。若以二十毫秒为控制周期，一次生成五步，占用一百毫秒的计划长度；如果观测在动作开始时已过七十毫秒，则末步的潜在数据龄更大。动作块长度不是总时延，也不等于所有步骤必须执行；系统可以只保留头部几步，在新鲜观测到达后重新评估。定义合同时写明时间戳的时钟、观测年龄上限、计划有效范围、每步速率以及取消信号如何切掉剩余动作。跨机器不能直接减两个未对齐的单调时钟。

例如采样时刻为六十，当前控制时刻为一百，单位均为毫秒，动作周期二十。第一步预期在一百，第二步在一百二十，因此其依赖观察的年龄分别四十和六十。如果合同要求年龄不大于六十，两步都可以进入模拟检查；再添第三步就变成年龄八十，不应在当前合同下接收整块。这个示例检查整个块，这是一种保守选择；有的系统只接收允许的前缀，若这样做必须把截断规则、信号和重新规划时机写出来。固定阈值只能作为设计例子，真实值要来自系统时延测量、任务风险和经过单独确认的安全边界。

## 拒绝之后不是一律发零

模型输出只是候选，不是最终授权。审查至少分输入完整性、数据新鲜、允许模式、关节或工作区约束、变化率与独立互锁。模型自报的置信度不能替代这些检查。新一轮计划还要有单调序号，确保重复或重放消息不会重启旧计划。电机闭环、手动接管、急停与物理保护需独立于模型进程。代理的速度即使很低，也可能重复产生同一动作；执行层还需考察整个计划的累计位移、负载和持续时间。本练习只限制每步绝对变化及累积终点；不声称涵盖碰撞、姿态或真实硬件安全。

回退含义取决于系统和动作空间。速度接口发送零通常意味着停止更新速度，但位置接口写零也许是跳回零点。断电、保持、限速退出或请求人接管并非可互换。设计时应由设备工程师在隔离条件下选择并验证策略，位置和载荷已不可信时不靠语言模型解释后继续。对课程的抽象仿真，任何请求不合格都返回“转入已有安全控制路径”的决定，不构造真实动作。记录为什么拒绝、输入的采样时间和策略版本，有助于分辨是模型选择异常还是接口沟通失败。若状态无法证实，不将缺失值补成零，也不设为正常。

## 智能策略的离线验证

先做接口回放，将已固定的观察和候选动作原样记录到测试文件。最小回放应包括合法命令、未来时间戳、故意延迟、超范围、消息重复与故障锁定；再在模拟中增加闭环扰动并记录轨迹。与原有规则基线比较时，保持场景分组、控制频率、任务判定和人工中止权限相同。离线成功只说明特定样本按合同处理，不证明模型能在新场景运动。实机前还要检查模型输入顺序、标准化参数、相机裁剪、执行器反馈、工件版本和可用急停。实验结果若只有通过率，应拆成可执行率、完成率、拒绝率和人为接管率，防止把大量拒答伪装成完美控制。

保存为 m11_lab.py，运行 python3 m11_lab.py。时间、坐标和阈值纯为教学参数。代码不接触任何设备，可把它当接口适配层的离线单元测试。

```python
from math import isfinite

def accept(plan, now, position, safe_mode, last_id):
    if safe_mode != 'simulation':
        return False, 'state'
    if type(plan) is not dict or plan.keys() != {'id','obs','frame','steps'}:
        return False, 'shape'
    n,t,steps=plan['id'],plan['obs'],plan['steps']
    if type(n) is not int or n<=last_id or type(t) is not int or not 0<=t<=now:
        return False, 'identity or time'
    if plan['frame']!='toy-xy' or type(steps) is not list or not 1<=len(steps)<=5:
        return False, 'contract'
    if now+20*(len(steps)-1)-t>60:
        return False,'stale'
    if not isinstance(position,(tuple,list)) or len(position)!=2:
        return False,'initial pose'
    if any(type(d) not in (int,float) or not isfinite(d) or abs(d)>1 for d in position):
        return False,'initial pose'
    x,y=position
    for step in steps:
        if type(step) not in (list,tuple) or len(step)!=2:
            return False,'shape'
        if any(type(d) not in (int,float) or not isfinite(d) or abs(d)>.2 for d in step):
            return False,'step'
        x,y=x+step[0],y+step[1]
        if not (-1<=x<=1 and -1<=y<=1):
            return False,'workspace'
    return True,(round(x,3),round(y,3))

base=dict(id=4,obs=60,frame='toy-xy',steps=[(.1,.1),(.1,-.1)])
def check(p, **kw):
    return accept(p,kw.get('now',100),kw.get('pos',(0.,0.)),kw.get('mode','simulation'),3)
assert check(base)==(True,(.2,0.))
assert check(dict(base,steps=base['steps']+[(0,0)]))==(False,'stale')
assert check(dict(base,id=3))==(False,'identity or time')
assert check(dict(base,obs=101))==(False,'identity or time')
assert check(dict(base,steps=[(float('nan'),0)]))==(False,'step')
assert check(base,pos=(.9,0))==(False,'workspace')
assert check(base,pos=None)==(False,'initial pose')
assert check(base,pos=(1.2,0))==(False,'initial pose')
assert check(base,mode='fault')==(False,'state')
print('accepted in mock, candidate endpoint:',check(base)[1])
print('PASS: stale block, old id, bad time, invalid values and faults rejected')
```

预期唯一合法样本的候选终点是零点二和零，加上第三步的命令虽然新增值为零仍因时间过期必须拒绝。若把模式改成故障，结果应直接拒绝，不做坐标计算。若你的版本把拒绝样本自动替换成零计划，那会掩盖错误，恢复显式拒绝后再测。独立再加一个每步均合法、总位移超过边界的样本，检验你没有只做局部幅度检查。真实系统还要考虑异常数值造成的计算溢出、环境状态缺失及时钟无效等情况，而不是只测试常见文档样例。

接口验收建议设三组时序。第一组发单次合法计划，随后没有新观察，确认旧候选按照合同到期；第二组发送同样的序号两次，确认重复不会设新的开始时间；第三组把新的观察与旧策略结果交错送达，确认只接受满足当前来源和版本的结果。一个平均时延既不能说明绝大多数数据是否够新，也不能说明极端延迟时是否会正确回退。可用人工模拟的时间戳先覆盖这些样例，不依赖电脑的真实时钟快慢。

当实验进入回放，要固定初始位置与工作区，保留每条拒绝的原因。一次故障可能同时触及多条边界，不应为了凑齐表格而掩盖优先级。先约定独立的故障状态优先，接着内容与时序，再管轨迹。给代码加一例初始位置缺失或已经在边界外的样本，确认它不被当成正常原点。报告要标出模拟位置、预期动作和实际测得反馈分别是什么，本课只有第一类。

## 自测与阅读

问：视觉识别和格式都对，是否可以执行？答：不充分，实际状态、时间、工作区和权限仍需核对。问：动作块可以减少调用次数，为什么可能降低反应？答：后段依赖旧观察，不能只看平均推理时长。问：水平线上挑一个成功视频有价值吗？答：可以展示能力边界，不能替代任务分母、故障覆盖和测试条件。验收需提交动作合同、离线测试记录和一份不通电的回退解释，列出尚未验证的设备假设。

- [OpenVLA 项目](https://openvla.github.io/)：检查论文和模型的动作定义及不同数据来源。
- [ACT / ALOHA 论文](https://arxiv.org/abs/2304.13705)：读动作分块如何用于模仿学习，不把它等同于本课合同。
- [ROS REP-103](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)：查单位和坐标约定，并核对你的项目是否采用。

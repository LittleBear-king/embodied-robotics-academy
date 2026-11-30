# R026｜Liveliness 与心跳：什么时候知道发布者失联，怎样才算恢复

先修 R025。课内小鸭只有虚构发布者、两层观察者和虚拟状态门，不接真实设备。先图区分发现和匹配、活跃证据、数据按期和业务就绪，再让发布者失去合格的活跃信号，核算检测时间；之后按新代、准备许可、首个合格状态、稳定确认的顺序模拟恢复。所有程序以 Python 局部对象和整数虚拟时钟运行，不启动 ROS 或真实服务，不用套接字、不访问现场网络和设备、不发送任何动作。

## 一｜有心跳却不能正常工作，没有新数据也不一定下线

虚构小鸭的关节观察进程有两个纸面部分。一个部分定期说明自身仍可被观察，另一个部分估计当前位置并不断生成带时间与来源的合格记录。如果估计器卡在某处，第一部分仍可能继续发信号；接收方看到“活跃”但拿不到合格数据。若诊断把前者当健康，界面会显示设备正常，实际工作却处于等待。相反，一个只在参数改变时才输出的新组件可以很久没有样本，但仍按规则证明其可用。此时没有周期状态并非一定失联，要把是否承诺周期输出、是否给出活动证据、当前业务是否需要待命分开写。

这种区分也适用于启动。节点首次出现在发现图上，是别的参与者收到了它的图信息，名字与类型可以帮助找到它；完成匹配说明某条边满足相关条件；观察到活跃续约则只给该活跃范围的近期证据；真正业务所需的第一条新鲜数据，还需要当前实例资格、来源和仓内流程都合适。每一条结论都有可能在另一条之前或之后出现，不应由一张全绿进程表替代这些门。课内异常全部来自脚本选择，有些对象故意完成发现却没有一副正常工作观测，以避免把连通和能力合写。

另有术语问题。有人把生产程序定期发出的 JSON 或专用诊断报文叫“心跳”，也有人把中间件活跃策略、系统守护程序检查和主控自身看门称为心跳。不同机制验证的范围不同。中间件的活动不等于某条算法循环正在完成，检查到一个线程的心跳也不代表输入新鲜或其他线程没有饥饿。试验图要给心跳事件标上发出方、覆盖范围、一次可用的起止时刻和观察者；收到未知来源的活动信息不应重置当前发布者的计时。如果要验证业务心跳，应说明它是每次循环开始写一笔，还是成功完成并检查输出才写，两者给出的安全证据差很多。

重要的是“没看见活动”也不直接等于知道进程确切何时停止。发送者可能不再运行，也可能观察者丢了随后信号、观察被停用、调度晚或证据过期。只在模型剧本中知道准确的停止时刻，拿这个量计算检测延迟是合法练习。真实维护报告通常需要更谨慎：最后一次可靠看到活动、首次发现租约不能证明、观察器状态与故障假设。课程使用“失联待确认”一类标签表达无法取得活跃证据，不实施自动恢复设备，也不将误判断吞掉。

## 二｜ROS 二术语辅助理解，课堂矩阵只覆盖明确策略

在 ROS 二官方资料中，Liveliness 表达实体仍活动的证明方式，租约时长规定续约期限。自动类会由相应中间件路径维持活动，官方教程也描述一个发布动作可让同节点的发布者更新相关活跃判定。按主题手动类的证明限定到对应发布器，应用可显式断言；历史设计说明也讨论写入数据导致相应的隐式活动。当在项目里辨认某种实际行为，必须核对发行版、中间件或启动组合的支持、自动活动的具体范围与事件层级。不要把早期设计文档对服务、旧枚举或默认的设想当作当前版本支持事实，本节只借用已明示的主题案例概念。

官方相容表里的两个明确种类有方向。自动提供能满足请求自动；自动提供不足以满足请求按主题手动；按主题手动提供可以满足自动或同类请求。在有限明确租约上，发布者提供的租约时长不大于订阅者请求的时长，表示它声明的续约约束足够强。这个比较只说明两端相容，不证明已经取得真实活动通知。默认、未知策略以及其他服务质量条件保持独立。若维护报告说“双方要求都是三秒”，必须问是双方显式值还是人工从环境推断，还要区分这是租约上界、心跳名义周期，还是检测完成上界。三者数值不同，不能填进同一列。

看一个课内反例。发布端按主题手动提供、订阅端按主题手动请求，在种类上相容。但发布方承诺的最长续约间隔为六拍，订阅者最多只愿等四拍。在这一维整体仍不相容。如果发布者实际恰在两拍间续过几次，也只是当时的行为，不能用来替配置承诺补签。反过来合同相容后若实测迟到，属于兑现层故障。真实测试还要把可靠性、发现等条件固定住，才能把不匹配归到这项。教材只运行纯逻辑，未观察任何真实回调。

```python
kinds = ("automatic", "manual_topic")
rank = dict(zip(kinds,(0,1)))
def permitted(offered, requested, offered_lease, requested_lease):
    if offered not in rank or requested not in rank:
        return "kind_unproven"
    if offered_lease is None or requested_lease is None:
        return "lease_unproven"
    assert offered_lease > 0 and requested_lease > 0
    if rank[offered] < rank[requested]:
        return "kind_incompatible"
    if offered_lease > requested_lease:
        return "lease_incompatible"
    return "eligible"

assert tuple(tuple(permitted(o,r,4,4) for r in kinds) for o in kinds) == (
    ("eligible","kind_incompatible"),("eligible","eligible")
)
assert permitted("manual_topic","manual_topic",6,4) == "lease_incompatible"
assert permitted("manual_topic","automatic",3,4) == "eligible"
assert permitted("unknown","automatic",1,4) == "kind_unproven"
assert permitted("manual_topic","automatic",None,4) == "lease_unproven"
print("PASS A: directional liveliness kind and finite lease compatibility")
```

这个表题还揭示一个容易混淆的角落。订阅请求自动而发布提供按主题手动时相容，不能反推订阅者能验证算法每次出结果。按主题证明的代码可以主动断言，断言位置在被测试的程序哪里仍需仔细读，活跃性质和结果质量是两条边。另一种叙述误差是“关了自动改手动能查出所有中断”。手动也需要断言位置和观测条件，如果一个独立线程不受任务阻塞影响，它继续断言时就仍有同类盲区。选策略时应先明确要检测的故障，再设计观察位置，而非只把词改成看似更严格。

## 三｜用两份观察图证明自动活动范围可能太粗

课内把一个虚拟节点拆成“关节状态”和“诊断”两类发布器。同节点诊断循环每隔两拍活动，关节状态只在第一拍真正完成，然后停摆。简化自动模型把诊断完成视为共享范围的续活，因为它仅试图说明节点存在；手动主题模型只允许对应关节角色更新自己的活跃戳。这样在第五拍可以出现“节点活动近期可证，但是关节角色久无活动”。与此同时，一个来自旧代或者其他同名角色的数据很新，却仍不是当前关节状态的证据。离线验收要把这种现象有意识保留下来，不消成一个绿灯。

这个小剧本不复刻某实现的自动断言调度，不涉及发现心跳包或带宽。在现实中，自动断言可以由传输层独立维护，课内用另一角色定期活动来表达同样的可观察盲点。业务层要求成功产生合格状态才推进进度，则只看关节成功事件，不能以诊断活动充当活动代的关节观测。比较两个模式时，只替换续约范围，维持同一时间表和寿命，归因会更可靠。测试时应写“群组活跃、本主题活跃、业务推进”的观察图，让看板直接告诉人哪一根线停了。

业务心跳也可以设计为携带阶段号、健康分类或一次完成的序号，但每个字段都要明确来源。若用递增工作编号表达业务进展，需要按当前代、序列和时间校验。一个没有完成任务却在活动线程里自增的数字，与单纯心跳并无本质差别。另一方面，没有变化的有效诊断也不能无条件判作停摆，一些流程的健康输出本来允许相同数值；看的是相应阶段的完成证据，不必要求内容数值动起来。实验里同时用时间和角色标识表达，不靠随机采样猜测其内部在做什么。

```python
events = [(1,"joint",True),(3,"diagnostic",True),(5,"diagnostic",True)]
def scope_view(events, tick, lease):
    used = [(t,role,completed) for t,role,completed in events if t <= tick]
    auto = [t for t,_,_ in used]
    manual_joint = [t for t,role,_ in used if role == "joint"]
    valid_joint = [t for t,role,done in used if role == "joint" and done]
    def recent(values):
        return bool(values) and tick-max(values) < lease
    return recent(auto),recent(manual_joint),recent(valid_joint)

assert scope_view(events,3,4) == (True,True,True)
assert scope_view(events,5,4) == (True,False,False)
assert scope_view(events+[(6,"joint",False)],6,4) == (True,True,False)
assert scope_view(events+[(6,"joint",True)],6,4) == (True,True,True)
print("PASS B: group liveliness can persist without joint liveliness or business progress")
```

最后两项的区别比类名更重要。关节角色在第六拍有了一次活跃声明但没完成有效观测，手动规则认为活动可见，控制资格仍没有。加入业务完成后，才同时推进两根钟。切勿因此说在所有真实机器人上只要把手动断言放到某个函数就一定安全；从观测到控制还有输入有效性、设备反馈、管理授权和独立看门。教材建立这层认知，不提供真实系统看门配置、执行路径或可用时延上限。

## 四｜把到约与发现超时分开计算

租约从哪一刻计起特别重要。课程选择观察者已经接受最后一个有效活动信息的时刻作为起点，设置长度为正数的半开维持区间。设第十拍确认，允许四拍，则到十四拍时旧租约已到期；这仅是脚本的可推定边界，不代表观察者已立即处理了事件。若它在第十三和第十六拍检查，中间没有新的有效信号，那么第十六拍才实际报告。后两拍差是观察机会带来的延迟。若监视线程因资源阻塞比检查计划更晚开始，还需把这个段另列，不能用一次课内逐拍调用证明生产警报能实时出现。

由这个结构可以导出两类可观测延迟。第一类从最后有效活动到检测报告，等于租约长度加上从到期到下一次有效检查的等待。第二类从故障真实发生到检测，这只有模拟剧本提供确切故障时刻才可直接计算。在纯内存例里，若第十一拍停止，最后确认仍是第十拍，系统第十六拍才报告，则相对最后见证延迟六拍，相对真实停止延迟五拍。两者即使只差一个拍也不是同一个指标。现实没有可信故障时标时，说“从最后证据到判定经过六拍”比“停机后六拍发现”准确。下游动作进入保持或等待的时间又是第三个时刻，不能合并。

离散的周期采样造成相位差。如果每三拍检查一次，在支持的整个时间区间内，任意到期落在前一次检查后，下一次检查一般还有零至两拍整数差；如果连续时间模型，则为不小于零且小于三拍的单位含义。若检查会漏拍、处理开销可变或监视路径停止，该界限需要另外假设，不能偷用固定周期推实际延迟。操作系统计时精度、恢复与通知传递还可能增加另一项预算。教材用两个不同检查相位演示同一租约不同发现时刻，并保留“尚无观测到期后的检查”这种未决，而不伪称触发。

```python
def first_report(last_valid, lease, polls):
    assert lease > 0
    expiry = last_valid + lease
    after = next((t for t in sorted(polls) if t >= expiry), None)
    return expiry, after, None if after is None else after-expiry

assert first_report(10,4,[10,13,16]) == (14,16,2)
assert first_report(10,4,[11,14,17]) == (14,14,0)
assert first_report(10,4,[9,12,15]) == (14,15,1)
assert first_report(10,4,[10,13]) == (14,None,None)
expiry, reported, lag = first_report(10,4,[10,13,16])
failure_in_fixture = 11
assert (reported-10, reported-failure_in_fixture, reported-expiry) == (6,5,2)
print("PASS C: lease expiry, observer detection, and failure-reference delay differ")
```

还要说如何处理同拍续到。课堂有两个可审阅约定，某节练习选的是先处理到期再看同拍输入，或者按已经记录的事件因果顺序处理；另一个合法约定是在同一拍先取本拍合格活动，再执行巡查。不同顺序可影响边界能否判过期，以及一个事件算成续约还是重新建立初始待恢复状态。前面的函数只处理没有同拍续到的固定剧本，不能从它反推出两者总是同结果。真实系统未必存在统一拍号或理想同时事件，应以清晰事件因果和观察侧的记录为准。课堂到期边界只作可重复约定，不替实际中间件下结论。

## 五｜心跳频率、租约和噪声容忍要写三个条件

心跳名义周期只描述在健康场景希望多快出现，合法观测间隔还包含发送抖动、传送、重排过滤和接收线程的调度。其中某些误差作用在两次观察差，而不只是一次延迟。给定事情全部理想，有一张心跳相距两拍的表；漏掉一次而下次正常看到，有效观察间隔可能变成四拍。若租约半开且也是四拍，在刚好边界便失去证明。比较计划必须明确允许一次缺失与否、观测器轮询计划和边界处理。本课没有概率假设，不用从一个四拍例子反推世界中断率；用它展现“希望能容忍少量漏见”怎样和“越快知道风险越好”产生冲突。

可以先用简单有条件的上界帮助思考。若两次连续生成的间隔不超过规定上界，并且可见性没有丢失，单次从实际生成到观察的附加时间落在零到二拍，两次观察间隔不超过生成间隔上界再加两拍，而不是把两个都加成四拍。原因是后一条最晚与前一条最早，使差拉大；前一条越晚反而缩短差。若前后附加延迟区间不同，应使用后一条上界减前一条下界。若中间允许漏掉一次，则生成间隔可能跨两次上界；若允许任意多次不存在有限保证。把这个逻辑的前提和结论写一起，不将极端界称为现场实测，也不保证这些界可以同时取到。

另一方面，缩短租约可以提早知道欠证，也可能将健康但延迟偶发偏大的流程判失联。延长租约减少一些这种检测，但业务可能在较长时间内拿旧证据决定。选择阈值是基于安全和业务成本的决策，不能用课堂数字推荐真机。若确有多类观察者，例如只读诊断和必须响应异常的操作层，它们对同一活动信号容许的失联时限可能不同；应分别记录各自租约与观察能力，并给业务阶段另写安全准则。不应该因为诊断界面默认使用宽限而令全部角色延后检测。

下面量算课堂里的最小观察裕量。对每个已声明的生成差上界、最多漏的计划信号数和附加时延范围，穷举两个端点时延的组合，在排序假设成立的例子上比较最大间隔。用严格大于这个含边界上界的租约，才能在该特定半开模型中确保最长合理空隙之前不会被宣布过期。若语义不同，建议重新写出不等式而不是把一个整数加一继续用。现实多个误差更复杂，本课的条件化结果不表示生产配置推荐。

```python
from itertools import product

def worst_observation_gap(period_bound, allowed_missing, jitter_low, jitter_high):
    nominal = (allowed_missing+1)*period_bound
    return max(nominal+b-a for a,b in product((jitter_low,jitter_high),repeat=2))

assert worst_observation_gap(3,0,0,2) == 5
assert worst_observation_gap(3,1,0,2) == 8
assert worst_observation_gap(3,1,4,6) == 8
def alive_at_peak(lease, peak):
    return peak < lease
assert not alive_at_peak(8,8) and alive_at_peak(9,8)
print("PASS D: conditional timing budget and half-open boundary")
```

如果测到的只是平均心跳间隔，不能用它替前文的确定上界；否则遇到长尾仍会出错。没有任何观测保证的情况下，只能报告有限剧本通过及待证。可以比较主动低频监视和业务完成更新的成本，但两者既不是替代关系，也不是更高频就一定更有效。如果接收与处理共享同一饱和线程，心跳再密也可能一起迟到，未必降低观察者实际检测时间。课程未开线程和没有调度设备，这类共同故障只做纸面讨论。能够指出采用哪个时钟、哪个证据源，从而给下一位维护者一张应补测清单，就是达成这一节的目标。

## 六｜建一张可以复盘的失联记录，而不是只存红灯

设剧本在一段窗口里确认了身份为当前小鸭、活动代七、编号二十的心跳。随后晚了一条活动代六的旧记录，外观上仍然新，另有虚构旁观者同名输出一次。如果任何有效载荷都刷新活动判定，就可能始终不报失联。好的记录至少有来源、运行身份、活动代、去重编号、观测时刻、验证状态和拒绝原因。为了保持教学单一，本例以接收这一侧虚拟时刻记最后确认时间，不使用发送者时钟去刷新，即使消息自称将来才发送。消息是否允许迟到多久是另外的有效性要求，若其原创造时间不可知则要表达未证；下面的例子把来源、代际和序号做成纯内存守卫。

新代开始时要忘掉旧代的最大编号，但不能让旧代的记录跨进来。若把编号分配视全局单调，理想的新代第一个编号一会因老代二十而被拒绝；若完全不比较代，只要因回落触发了“重启”就把活动翻转，旧消息亦可不小心进入。课堂由外部合成管理信号明确激活新代，不从一条自称更大的收到消息决定。重置后当前没有活跃证据，要等首个合格心跳；记录没有看到首心跳与已经判了前代失联应在报告里都保留。若现实出现身份冲突、同一序号内容不同或分区分裂，防护需独立设计，本课不模拟信任建立或故障仲裁。

对重复，决定它能否续约。例如若一个旧已确认标识由于缓存迟到同刻再次出现，用它刷新租约就可能让丢失发布被重复掩盖。教学模型规定单调前进的编号才可续活，收到重复只写为否定证据。真实心跳协议若只表达周期事件，内部应有已同意的防陈旧方式；只要能区分当前已发生的新活动和对旧信息的重复递交即可，不必照抄编号设计。若发送方时钟跳回或计数环绕，采用同代严格单调规则还有约束，协议如何处理这种情况需明确。此处整数不回绕，故意保持可解释。

```python
class Evidence:
    def __init__(self):
        self.owner, self.generation = "paper_duck", 7
        self.number, self.last = 0, None

    def add(self, owner, generation, number, at):
        if (owner,generation) != (self.owner,self.generation):
            return "other_context"
        if number <= self.number:
            return "repeat_or_old"
        if self.last is not None and at < self.last:
            return "unordered_observer"
        self.number,self.last = number,at
        return "advanced"

    def activate(self, new_generation):
        assert self.generation < new_generation
        self.generation,self.number,self.last = new_generation,0,None

e = Evidence()
assert e.add("paper_duck",7,20,10) == "advanced"
assert e.add("paper_duck",7,20,11) == "repeat_or_old"
assert e.add("paper_shadow",7,21,12) == "other_context"
assert e.add("paper_duck",6,50,13) == "other_context"
assert e.add("paper_duck",7,21,9) == "unordered_observer" and e.last == 10
e.activate(8)
assert e.last is None
assert e.add("paper_duck",7,22,14) == "other_context"
assert e.add("paper_duck",8,1,14) == "advanced" and e.last == 14
print("PASS E: current source and fresh identity alone advance liveness")
```

上面的纸面续约依赖观察器的时钟顺序。若观测系统本身暂停、处理队列不再接收或只留不完整的片段，单凭“最后一次活动距今长”不能确定对方停止的原因，但可以降到缺少有效证据的状态。诊断里另列观测覆盖与身份有效性。最好给现场复盘标出原始到达与程序应用的时刻，防止一段未运行的监控在重启时把积压活动成批填成刚发生。用主机墙钟直接重写观测年龄也有陷阱，下节将对比单调钟和仿真钟，这里暂时只用一个可信的纸面钟。

## 七｜失活观察必须来自没有跟着失去的那一侧

一根重要的心跳不应只由发心跳的部分自己判定。系统如果整套暂停，不运行的代码也不能及时写“我停止了”。真正需要快速确认时，应由仍能工作且能追踪相关活动的观察者负责；它也可能与上游共享计算、调度或供能而同时失效。在设计评审里说明监视的共同依赖：若它和关节处理用同一受阻回调线程，那么一次共同饥饿会同时使业务和监视停止。高频写心跳未必帮助发现；资源耗尽时两个部分可能一起滞后。本课程不改变系统，实现方式只能在实际项目中经批准选择。课堂先把观察者状态独立写入，用有限证据讨论何时结论应是未决。

在这层需要区分“信号不可用”和“观察者不可用”。观察者正常工作且已超租约可记录未见活动；观察者自身在线性没证据时，即使已过数据列的最后时刻也应注明不能归因。另一方面，业务可能按设计暂不认可未知证据，保持没有资格的状态；这与诊断确诊发布者停止不是同一个结论。课程的简化结果用三个字段表达：当前确认、是否缺活动、哪个观察前提未知。只有虚拟跟踪计划明示的停止拍，才用作检测延迟基准。没有故障注入标签的真实数据不要凭猜的电机状态填故障时刻，保留最后和首次证据形成的区间。

以下按固定计划只在显式检查时判定，同时拿两份观察可用窗口比较。一份在到期瞬间可作报告；另一份观察者那拍中断，后续恢复才得到第十七拍报告。若整段未观察到可用检查，不能返回“从未失活”，只能说没有对应检测证据。为保持因果清楚，模型假设从最后有效活动之后没有新的接受记录；如果存在有效续约，需要先更新这个初始点。注意“首个有效检查”与“一次真实到期触发的工作”不应等同，课内只有前者。

```python
def checked_silence(last, duration, ticks, available):
    record = []
    for t in ticks:
        if not any(a <= t < b for a,b in available):
            record.append((t,"observer_unproven"))
            continue
        result = "lease_gap" if t-last >= duration else "still_covered"
        record.append((t,result))
    reported = next((t for t,status in record if status == "lease_gap"),None)
    return reported,tuple(record)

plan = [11,14,17]
assert checked_silence(10,4,plan,[(11,18)])[0] == 14
assert checked_silence(10,4,plan,[(11,13),(16,18)]) == (
    17,((11,"still_covered"),(14,"observer_unproven"),(17,"lease_gap"))
)
assert checked_silence(10,4,plan,[(11,13)])[0] is None
print("PASS F: detection evidence requires an independent observed check")
```

后来检查发现缺少活动，可回推理论到期第十四拍，但它不是第十四拍已经被看见的诊断。把这两个值分开，能解释恢复系统为什么比理想预期慢。如果事故时间表还有关节状态持续更新的记录，可能说明活动监视自身发生了分类问题，不是一定能单向指责发布者。现实中若取到了真实日志或边界观测，也要核它所属会话与时间单位；课程本地剧本没有读取外部日志。报告读者应看见所有限制而非只得到一个“看门狗有效”的口号。

## 八｜恢复顺序不是在旧连接上补一条信号

假想第一个失联期结束后，机器人应用尝试重新建立状态。我们让纸面管理者先宣告新代及受控准备，旧信号即使来自同名角色也无权通过。随后要取得新发布者的活动证据；它只说明当前代可被看到，并不证明状态估计已经产出。再要求正确当前代的配置完成、取得合格数据，并有第二条独立合格记录证明不是单次偶然。真正系统也许需要人工确认或更多依赖，规则由实际危险分析与交付决定，本例的两条只是便于推理。所有判断严格按剧本，不发动作或执行真实重启。

为了能复盘，前置条件踩错顺序时不要悄悄缓存成将来的证据。假定状态样本在准备完成前到达，不能因为准备后来完成就回溯改变当时“未就绪”的结论。它可以进入诊断，但门要等下一条当前合格样本。反过来，当前发布者恢复了活动信号而业务没有新样本，不能直接从“失联”跳成“全部合格”。最后阶段的一份合格数据也可能在下一拍过期或重复，计数无法继续。课内选择两条不同序号、当前代且质量合格的观察作为恢复门，遇不合格样本清掉恢复计数。不同规则可在记录中解释，不能只为方便把等待前积攒的同一旧值算两份。

对应的正向轨迹如下：旧代先有故障纪录；管理开始新代；先来一条过早的数据；新代收到活动信号与配置完成；首条合格后来了重复项；第二条号正确但不新鲜；计数重置，然后连续接到两份合格记录，门才给纸面就绪。顺序被打乱时也要写出状态为何不前进。事实上观察到一条当前代心跳只有新状态恢复的一项资格。课件把它设计成一个事件点，不取代真正救援流程、设备安全功能或现场独立确认。此处没有机器人行动指令，输出只用来评阅状态机。

```python
class Recovery:
    def __init__(self):
        self.epoch = 7
        self.events = [(7,"lost")]
        self.started = False

    def start(self, epoch):
        assert epoch > self.epoch
        self.epoch, self.started = epoch, True
        self.activity, self.configured = False, False
        self.count, self.seq = 0, 0

    def step(self, epoch, kind, seq=0, fresh=True):
        if not self.started or epoch != self.epoch:
            return "ignored_context"
        if kind == "heartbeat":
            self.activity = True
            return "seen_alive"
        if kind == "configured":
            if not self.activity:
                return "not_observed_yet"
            self.configured = True
            return "config_confirmed"
        assert kind == "sample"
        if not self.configured:
            return "too_early"
        if seq <= self.seq:
            return "repeat_or_old"
        self.seq = seq
        self.count = min(2,self.count + 1) if fresh else 0
        return "paper_ready" if self.count == 2 else "wait_for_more"

r = Recovery()
r.start(8)
assert r.step(7,"heartbeat") == "ignored_context"
assert r.step(8,"sample",1) == "too_early"
assert r.step(8,"configured") == "not_observed_yet"
assert r.step(8,"heartbeat") == "seen_alive"
assert r.step(8,"configured") == "config_confirmed"
assert r.step(8,"sample",2) == "wait_for_more"
assert r.step(8,"sample",2) == "repeat_or_old" and r.count == 1
assert r.step(8,"sample",3,fresh=False) == "wait_for_more" and r.count == 0
assert r.step(8,"sample",4) == "wait_for_more"
assert r.step(8,"sample",5) == "paper_ready"
assert r.events == [(7,"lost")]
print("PASS G: new epoch, liveness, configuration, fresh states in order; old fault remains")
```

这个模型还没有对恢复确认中再次失去活动的完整周期做定时器组合。在现实设计中同时要独立监督活动和有效数据，恢复半途中失去任一前提时重新退回等待；状态保持或再次失联的理由都要可追。若课程练习希望加入这个分支，可把第三节的活跃判据、第四节的到约与此状态机连成一个内存脚本，不能直接说一个真布尔值保证一直为真。上例始终在一段有课内活动证据的合成恢复窗口里运行，证据失效应由另一个事件明确输入。尤其不要将就绪重新设定为直接启动实际设备的动作，这一课只区分证据与资格。

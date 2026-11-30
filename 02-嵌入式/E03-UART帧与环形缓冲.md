# E03｜UART、应用帧与环形缓冲

先修：会用十六进制表示字节，分清中断事件与任务执行周期。约两小时。产出一份能抵抗随机分段、错误校验和缓冲拥塞的本机模拟程序，以及可复查的丢弃计数。练习不打开串口，不连接机器人。

## 先问你丢的是哪一层

发送方把一个结构体写给驱动，接收方一次读到了三个字节。这通常不是通信坏了。串口向上交付的是有序字节流，不承诺把某次发送调用变成某次接收调用；驱动、操作系统调度、缓冲大小与超时时间都会改变每次读出的范围。同一条应用消息可能在中间分开，也可能几条挤进一次读取。接收方把一次读取当一帧，就会在空载时显得正确，负载高时偶发报错。遇到这种故障，应先记录原始字节及读出的分段位置，再检查解析器是否保留未完成状态。

UART 是异步串行接口的一种常见形式。典型空闲状态和起始位极性是逻辑高与逻辑低，接收方在起始位边沿附近寻找采样同步，随后按约定速率采样数据位，再检查校验位和停止位。用八个数据位、无奇偶校验、一个停止位的格式时，每个字节占一个起始位、八个数据位和一个停止位，总共十位。串口线上标称每秒一一五二零零位，连续传输的原始上限因此是一一五二零字节每秒。这里没有把每次发出命令间的空闲、收发方向切换和应用帧开销算进去。芯片可配置倒相或其他格式时，实际波形必须按本机设置和参考手册判断。

异步意味着两端没有共享采样时钟，而非无需时序。接收采样越靠后，两端位周期的差异累积得越多；允许误差还受过采样结构、开始边沿的定位、位数和电气噪声影响，不要把一个孤立百分比当作所有硬件的保证。手册若把波特率寄存器分为整数和分数字段，要从实际外设时钟与采样配置反推出双方的实际位周期。用示波器测一个稳定重复字符的位宽，是与时钟树独立的证据。物理层也不能省略：板上逻辑电平串口、传统串行接口和差分总线不是同一个电气接口；插头形状和引脚一样不代表可直接相连。

## 给字节流画出边界

本课自己定义一个教学帧：两个同步字节，两个头字段分别表示载荷长度和消息序号，接下来是载荷，最后是两个校验字节。多字节校验值按大端排列，校验输入包含长度、序号、载荷，不包含同步字。长度限定为零到三十二；这样解析器遇到噪声误造的长度，最多需要积攒有限字节。若载荷固定为十六字节，线上总字节数二十二，应用层净比例为十六除以二十二，连续发送时净吞吐约八三七八字节每秒。每帧纯线上时间约一点九一毫秒。若周期要求一毫秒至少传一帧，不要先优化解析器；仅串行化时间就不满足这个假设的预算。

循环冗余校验不是加密或身份验证。双方必须完整约定多项式、初值、反射、末异或、校验覆盖以及结果在线上的字节顺序。只说“使用十六位校验”无法复现。这里使用 Python 标准库中的多项式十六进制一零二一和初值全一；用 ASCII 数字一到九做已知输入，结果应为十六进制二九 B 一。若换成硬件校验外设，还要验证它如何处理写入宽度、输入顺序、可编程选项。协议实现中建议保存至少一个规范测试向量，而非只测试自己生成的帧能被自己解析。

出现坏校验时，从候选同步字跳过一个字节重新搜索，而不是抛掉缓存里所有数据。这样不是证明一定不会误认：同步字可以出现在载荷中，坏长度也可能让解析暂时等待。应用可以用长度约束、完整校验加速恢复，长时间未完成的候选还可以按明确的空闲超时作废。超时必须与允许的帧内间隔、系统调度以及连接模式相容，过短会主动丢掉正常帧。协议若要求严格重同步，可进一步研究带定界符的字节转义，并用任意切分、载荷含定界符、过长字段和尾部断帧验证。

## 环形缓冲和背压

环形缓冲是固定空间加两个逻辑位置；位置到数组末尾后绕回，数据本身不需要整体搬动。本实验用保留一空槽的方式区分满与空。写位置等于读位置表示空，下一个写位置等于读位置表示满，名义长度六十四的数组可存六十三字节。某些设计额外保存计数来用满整个空间，跨中断或线程时共享计数反而使读改写更难管理。单生产者和单消费者也有发布顺序问题，写者必须先放好数据再发布写位置，读者先取得发布后的可见状态再读数据；在不同架构上按工具链和平台的并发保证实现，不能只在对象前加易变限定符。若两个中断都在写入，此处单写者的前提已经不成立。

当消费者短时间不运行时，容量应覆盖这段阻塞时间乘以到达速率，再加上初始积压和缓冲器枚举方面的余量。以标称一一五二零字节每秒和四毫秒阻塞估算，一段连续流可到四十六到四十七字节；名义六十四的缓冲尚有余量，却不能扛住十毫秒的连续到达。硬件流控可暂停新数据，但并非任意模块都支持，并且已在线上的字节仍会到达。应用层限速、命令队列限长和丢弃策略是另一类手段。实时传感器状态可能只保留最新样本，配置写入或安全相关事件则不能静默覆盖。出现溢出应给计数和足够上下文，不要掩饰成一次普通的 CRC 错误。

## 实验：在固定容量模型里分包、串包、坏包

保存为 `uart_lab.py`，运行 `python3 uart_lab.py`。这是功能验证，不是目标芯片上零拷贝或实时行为的证明。

```python
from binascii import crc_hqx

SYNC = b"\xaa\x55"

class Ring:
    def __init__(self, n):
        self.data = bytearray(n)
        self.r = self.w = self.lost = 0

    def push(self, chunk):
        for b in chunk:
            nxt = (self.w + 1) % len(self.data)
            if nxt == self.r:
                self.lost += 1
            else:
                self.data[self.w] = b
                self.w = nxt

    def drain(self):
        out = bytearray()
        while self.r != self.w:
            out.append(self.data[self.r])
            self.r = (self.r + 1) % len(self.data)
        return out

def frame(seq, payload):
    body = bytes([len(payload), seq]) + payload
    return SYNC + body + crc_hqx(body, 0xffff).to_bytes(2, "big")

class Parser:
    def __init__(self):
        self.buf = bytearray()
        self.bad_crc = self.bad_len = 0

    def feed(self, chunk):
        self.buf.extend(chunk)
        out = []
        while True:
            i = self.buf.find(SYNC)
            if i < 0:
                self.buf[:] = self.buf[-1:] if self.buf.endswith(SYNC[:1]) else b""
                return out
            del self.buf[:i]
            if len(self.buf) < 4:
                return out
            size = self.buf[2]
            if size > 32:
                self.bad_len += 1
                del self.buf[0]
                continue
            end = 6 + size
            if len(self.buf) < end:
                return out
            body = self.buf[2:end-2]
            crc = int.from_bytes(self.buf[end-2:end], "big")
            if crc_hqx(body, 0xffff) != crc:
                self.bad_crc += 1
                del self.buf[0]
                continue
            out.append((body[1], bytes(body[2:])))
            del self.buf[:end]

assert crc_hqx(b"123456789", 0xffff) == 0x29b1
bad = bytearray(frame(8, b"x"))
bad[-1] ^= 1
stream = b"noise" + SYNC + bytes([255, 4]) + frame(7, b"\xaa\x55") + bad + frame(9, b"ok")
for width in range(1, len(stream) + 1):
    ring, parser, got = Ring(64), Parser(), []
    for i in range(0, len(stream), width):
        ring.push(stream[i:i+width])
        got.extend(parser.feed(ring.drain()))
    assert got == [(7, SYNC), (9, b"ok")]
    assert (ring.lost, parser.bad_len, parser.bad_crc) == (0, 1, 1)
ring = Ring(4)
ring.push(b"ABCDE")
assert ring.lost == 2 and ring.drain() == b"ABC"
ring.push(b"FG")
assert ring.drain() == b"FG"
print("OK: splitting, framing, resync, wrap and overflow")
```

## 验收、排查与自测

正常通过时应有两帧输出记录，序号七和九，错误长度及错误校验各一次。代码最后只打印汇总，复盘时可另把解析结果打印出来。把解析器改成遇到坏校验清空所有缓存，再把分包宽度设成整段长度，后面的好帧应该消失。测试由失败变回成功，比只看一次成功更能证明它真的检验了恢复逻辑。缓冲溢出后的上层恢复应另行设计，不能据此假设失败帧一定受保护。还可以故意在任意位置丢掉一字节，验证后续序号跳变能被上层发现。序号回绕要按有效位宽处理，重复和倒序行为由协议另定义。

自测一：串口包头总丢，先查什么？答：把接收缓冲、一次读的字节数、原始流和解析状态分别记录，不能先定性是波特率。自测二：两端 CRC 对不上但原始载荷相同？答：核查初值、反射和输出字节序，还要检查范围是否包含头字段。自测三：平均到达速率小于处理能力为何仍会溢出？答：短时突发或调度停顿可积压超出有限容量，平均利用率不能限制最大积压。最终笔记应有单位、假设、已有断言和未实测范围，不给当前任何串口设备写入命令。

- [Python 标准库 binascii](https://docs.python.org/3/library/binascii.html#binascii.crc_hqx)：核对校验函数输入和初值。
- [Linux 内核环形缓冲文档](https://docs.kernel.org/5.18/core-api/circular-buffers.html)：对比单生产者、消费者位置与内存顺序；其中内核接口不要照搬到 MCU。

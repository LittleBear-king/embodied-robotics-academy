# LN020 收发账本复现：验收包

- 输入：replay_ledger.py 的 fixture，固定任务计划与覆盖清单 1…21。
- 双端日志和状态表：expected.txt。它是该候选的文本基线，不是独立参考算法。
- 正反检查：脚本中的固定预期与独立集合算法；缺第 5 行须返回 COVERAGE。
- 环境：Python 3.8+，无外部依赖。全部数据为虚构，无实际网络、接口、设备或系统时钟。

从 LN020 候选根目录运行：

```sh
python3 LN020-练习/replay_ledger.py
python3 -O LN020-练习/replay_ledger.py
python3 LN020-练习/replay_ledger.py | diff -u LN020-练习/expected.txt -
```

预期：14 项固定检查 + 117 次独立集合投影；对端按期 2、客户端按期 0；最终四列清零；单删第 5 行仍须拒绝。详见课程正文。

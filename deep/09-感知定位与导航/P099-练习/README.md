# P099 可独立带走的合成回放包

需要 Python 3.10+，只使用标准库。将本目录复制到一处空目录；保持四项核心文件相邻：replay_bundle.py、manifest.json、fixtures.json、oracle.json。README 不是程序依赖。

    python3 -IB replay_bundle.py
    python3 -IB replay_bundle.py --test

输出四个严格限定的课堂状态。输入完全合成。脚本不读取或接受真实数据，也不访问网络或设备。摘要校验证明内容与本包清单匹配，不能认证清单的来源。期望表的独立来源是课程所述的手算值。

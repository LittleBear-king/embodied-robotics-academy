# LN030 整阶段验证包

输入、计划和三个纸面场景固定在 drop_evidence.py；expected.txt 是留存输出，不是独立算法。独立算法按身份集合核对。候选根目录复跑：

```sh
python3 LN030-练习/drop_evidence.py
python3 -O LN030-练习/drop_evidence.py
python3 LN030-练习/drop_evidence.py | diff -u LN030-练习/expected.txt -
```

预期：10 项固定、15,625 项独立对照，删去末行必须拒为 COVERAGE。无真实接口、流量、网络、设备或时钟访问。

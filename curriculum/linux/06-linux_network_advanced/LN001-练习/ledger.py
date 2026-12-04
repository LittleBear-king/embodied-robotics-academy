"""纸面 Ethernet II / IPv4 / UDP 账本，不打开套接字。"""
from fractions import Fraction as F

def ledger(app):
    if type(app) is not int or not 0 <= app <= 1472:
        raise ValueError("单个未分片 UDP 应用数据必须是 0..1472 整数字节")
    ip = app + 28
    pad = max(0, 46-ip)
    mac = 14+ip+pad+4
    return dict(app=app, ip=ip, pad=pad, mac=mac, slot=mac+20)

def profile(lengths, rate=1_000_000_000):
    rows = [ledger(x) for x in lengths]
    if not rows or type(rate) is not int or rate <= 0:
        raise ValueError("批次不能为空，额定速率必须为正整数 bit/s")
    bits = 8*sum(r["slot"] for r in rows)
    useful = 8*sum(r["app"] for r in rows)
    return dict(pps=F(len(rows)*rate,bits), goodput=F(useful*rate,bits),
                cycle_s=F(bits,rate), burst_s=F(bits-96,rate))

if __name__ == "__main__":
    print("应用B IP包B 填充B MAC帧B 槽B 理论帧/s 应用Mbit/s")
    for n in (0,18,19,100,1472):
        r,p=ledger(n),profile([n])
        print(n,r['ip'],r['pad'],r['mac'],r['slot'],
              f"{float(p['pps']):.3f}", f"{float(p['goodput']/10**6):.6f}")

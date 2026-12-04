"""纯离线教学数据；整数微秒，示例速率误差取零。"""
from dataclasses import dataclass
@dataclass(frozen=True)
class Mark:
    clock:str
    boot:int
    t:int
    uncertainty:int=0
# 映射 offset = 主机 - 设备；真实请求到达时刻介于本地两次读时钟之间
def bracket(tx, device, rx):
    if tx>rx: raise ValueError("倒序边界")
    return tx-device,rx-device
def interval(m,cal):
    v=cal.get((m.clock,m.boot))
    if v is None: return None
    return m.t+v[0]-m.uncertainty,m.t+v[1]+m.uncertainty
def diff(a,b):
    if a is None or b is None:return None
    return b[0]-a[1],b[1]-a[0]
def run():
    c={("host",7):(0,0),("cam",3):bracket(10000,4000,10060)}
    rows=[
        (21,Mark("cam",3,4200,5),Mark("host",7,10500),Mark("host",7,10600)),
        (22,Mark("cam",3,4700,5),Mark("host",7,11200),Mark("host",7,11500)),
        (23,Mark("cam",4,200,5),Mark("host",7,11550),Mark("host",7,11720))]
    result=[]
    for seq,*marks in rows:
        a,p,s=[interval(m,c) for m in marks]
        result.append((seq,a,p,s,diff(a,p),diff(p,s),diff(a,s)))
    return result
if __name__=="__main__":
    rows=run()
    assert rows[0][1:]==((10195,10265),(10500,10500),(10600,10600),(235,305),(100,100),(335,405))
    assert rows[1][-1]==(735,805)
    assert rows[2][1] is None and rows[2][-1] is None and rows[2][-2]==(170,170)
    assert diff((10,13),(11,14))==(-2,4)
    try:bracket(15,20,14)
    except ValueError:pass
    else:raise AssertionError("倒序锚点未被拒绝")
    print("序号 | 采集区间 | 处理入口 | 发布入口 | 采集到处理 | 处理到发布 | 源到发布 单位:us")
    for r in rows: print(*r,sep=" | ")

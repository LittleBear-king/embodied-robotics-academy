"""MuJoCo 3.11.0 offline two-controller comparison, no hardware or viewer."""
from __future__ import annotations
import argparse,csv,hashlib,io,math,random
from pathlib import Path
from itertools import product
ROOT=Path(__file__).resolve().parent
TASKS={"fast_light":(.012,.014,0,.120), "fast_heavy":(.045,.025,0,.120),
       "delay_light":(.012,.014,8,.120), "delay_heavy":(.045,.025,8,.120)}
CONTROL={"soft":(2,.20),"sharp":(5,.12)}
SEEDS=range(8)
DT=.005
COLUMNS="task seed method ref1 ref2 pulse disturbance_step mae score".split()
def spec(seed):
    r=random.Random(1009+seed*139)
    return (r.uniform(.27,.57)*r.choice((-1,1)), r.uniform(.16,.46)*r.choice((-1,1)),r.uniform(-.20,.20),r.randrange(80,106))
def observe(theta,omega,history,steps):
    history.append((theta,omega))
    return history[max(0,len(history)-1-steps)]
def simulate(mj,task,seed,method):
    inertia,damp,delay,scale=TASKS[task]
    kp,kd=CONTROL[method]; r1,r2,pulse,k=spec(seed)
    model=mj.MjModel.from_xml_string(f'''<mujoco><option gravity="0 0 0" timestep="{DT}" integrator="RK4"/>
    <worldbody><body><joint name="q" type="hinge" axis="0 0 1" damping="{damp}"/>
    <inertial pos="0 0 0" mass="1" diaginertia="{inertia} {inertia} {inertia}"/></body></worldbody>
    <actuator><motor joint="q" ctrllimited="true" ctrlrange="-.8 .8"/></actuator></mujoco>''')
    d=mj.MjData(model); history=[]; cost=[]
    for i in range(360):
        q=float(d.qpos[0]); v=float(d.qvel[0]); z,w=observe(q,v,history,delay)
        ref=r1 if i<160 else r2; u=max(-.8,min(.8,kp*(ref-z)-kd*w))
        d.ctrl[0]=u; d.qfrc_applied[0]=pulse if k<=i<k+14 else 0
        cost.append(abs(ref-q)); mj.mj_step(model,d)
    mae=math.fsum(cost)/len(cost); return (task,seed,method,r1,r2,pulse,k,mae,1-mae/scale)
def build():
    import mujoco as mj
    if mj.__version__!="3.11.0": raise SystemExit("reference replay needs MuJoCo 3.11.0; use audit.py for frozen results")
    buf=io.StringIO(newline=""); writer=csv.writer(buf,lineterminator="\n");writer.writerow(COLUMNS)
    for t,s,m in product(TASKS,SEEDS,CONTROL):
        row=simulate(mj,t,s,m);writer.writerow([f"{x:.12f}" if isinstance(x,float) else x for x in row])
    return buf.getvalue().encode()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);a=p.parse_args()
    b=build()
    if a.out:
        if a.out.exists():raise SystemExit("refusing to overwrite: "+str(a.out))
        a.out.write_bytes(b)
    else:
        frozen=(ROOT/"scores.csv").read_bytes()
        if b!=frozen:raise SystemExit("byte mismatch; compare versions and per-cell deltas; do not replace results")
    print(f"64 evaluation episodes; 23040 steps; sha256={hashlib.sha256(b).hexdigest()}")

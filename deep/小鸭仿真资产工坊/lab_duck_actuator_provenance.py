#!/usr/bin/env python3
"""Read pinned Git blobs and do dimensional arithmetic; no simulator/framework imports."""
import json
import re
import subprocess
from decimal import Decimal as D
from pathlib import Path

repo = Path("~/work/duck/duck-rl-lab").expanduser()
rev = "bbefb033cd32dbf9de995f8ed4e5318f524d542d"
folder = "src/mjlab_microduck"

def read(name):
    return subprocess.check_output(["git","-C",str(repo),"show",f"{rev}:{folder}/{name}"],text=True)

w=read("robot/xgoduck_constants.py")
ro=read("robot/xgoduck_roller_constants.py")
st=read("robot/xgoduck_roller_standup_constants.py")
task=read("tasks/xgoduck_roller_standup_env_cfg.py")
assert 'params" / "1910_m6.json"' in w
assert "_roller_actuators = deepcopy(actuators)" in ro
assert "1910_m6_standup_swizzle.json" in st and "delay_min_lag=3,delay_max_lag=6" in st
assert "not BAM JSON command_delay" in w
dt_ms=D(re.search(r"cfg\.sim\.mujoco\.timestep\s*=\s*([.0-9]+)",task)[1])*1000
dec=int(re.search(r"cfg\.decimation\s*=\s*(\d+)",task)[1])
params=json.loads(read("robot/xgoduck_roller/1910_m6_standup_swizzle.json"),parse_float=D)
modes=[k*dt_ms for k in range(3,7)]
assert modes==[12,16,20,24] and dt_ms*dec==20
assert D("6.004")<params["command_delay"]*1000<D("6.006")
assert params["actuator"]=="sts3215"
print(f"PASS {rev[:7]}: shared roller fit vs stand-up override")
print(f"PASS timing: step={dt_ms:g} ms; configured delay steps -> {[int(x) for x in modes]} ms; policy={dt_ms*dec:g} ms")
print(f"PASS separate fit field: {params['command_delay']*1000:.6f} ms, actuator label is software")
factor=D('9.80665')/100
rated=D('2.2')*factor
stall=D('9')*factor
assert D('.215')<rated<D('.217') and D('.882')<stall<D('.884')
print(f"PASS standard-unit conversions for manual FEETECH 4.8 V table entries: {rated:.6f}, {stall:.6f} N m")

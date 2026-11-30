#!/usr/bin/env python3
"""Pin-source and synthetic gauge check. Reads Git objects only."""
from fractions import Fraction as F
from math import degrees,isclose
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET

root=Path("~/work/duck/duck-rl-lab").expanduser()
rev="bbefb033cd32dbf9de995f8ed4e5318f524d542d"

for rel in ["xgoduck/robot_walk_backlash.xml","xgoduck_roller/robot_backlash.xml"]:
    p=f"{rev}:src/mjlab_microduck/robot/{rel}"
    s=subprocess.check_output(["git","-C",str(root),"show",p])
    xml=ET.fromstring(s)
    j=xml.find(".//worldbody//joint[@name='passive_left_knee_backlash']")
    assert j is not None and j.get("class")=="backlash"
    d=xml.find(".//default[@class='backlash']/joint")
    assert d is not None
    l,h=map(float,d.get("range").split())
    assert isclose(degrees(l),-1.5,abs_tol=1e-12)
    assert isclose(degrees(h),1.5,abs_tol=1e-12)
    print(f"PASS {rel}: endpoints {degrees(l):.1f}, {degrees(h):.1f} deg, span {degrees(h-l):.1f} deg")

step=F(360,4096)
def decide(count):
    lo=max(F(0),(count-1)*step)
    hi=(count+1)*step
    lim=F(1,2)
    return lo,hi,("pass" if hi<=lim else "fail" if lo>lim else "unknown")
for n,expected in [(4,"pass"),(5,"unknown"),(6,"unknown"),(7,"fail")]:
    low,high,s=decide(n)
    assert s==expected
    print(f"PASS {n} counts: [{float(low):.6f}, {float(high):.6f}] deg -> {s}")

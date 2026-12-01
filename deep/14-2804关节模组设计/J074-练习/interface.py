"""J074 offline fixture validator. It is not a general URDF parser."""
import json
from math import isfinite, hypot, pi
from pathlib import Path
from xml.etree import ElementTree as ET


def field(node, path, attr):
    target = node.find(path)
    if target is None or attr not in target.attrib:
        raise ValueError("missing " + path + "@" + attr)
    return target.attrib[attr]


def number(value):
    x = float(value)
    if not isfinite(x):
        raise ValueError("nonfinite number")
    return x


def vec(s):
    v = tuple(map(number, s.split()))
    if len(v) != 3:
        raise ValueError("expected three components")
    return v


def named(nodes):
    names = [x.attrib.get("name", "") for x in nodes]
    if not all(names) or len(set(names)) != len(names):
        raise ValueError("empty or duplicate name")
    return dict(zip(names, nodes))


def validate(xml, sidecar):
    doc = ET.fromstring(xml)
    if doc.tag != "robot":
        raise ValueError("not a robot root")
    links = named(doc.findall("link"))
    joints = named(doc.findall("joint"))
    children = {name: [] for name in links}
    incoming = set()
    for joint in joints.values():
        p = field(joint, "parent", "link")
        c = field(joint, "child", "link")
        if p not in links or c not in links or c in incoming:
            raise ValueError("unknown link or more than one incoming edge")
        incoming.add(c)
        children[p].append(c)
    roots = set(links) - incoming
    if len(roots) != 1:
        raise ValueError("expected one root")
    root, = roots
    seen, todo = set(), [root]
    while todo:
        link = todo.pop()
        if link in seen:
            raise ValueError("cycle")
        seen.add(link)
        todo.extend(children[link])
    if seen != set(links):
        raise ValueError("unreachable cyclic component")
    if set(links) != {"base", "lever"} or root != "base" or set(joints) != {"paper_hinge"}:
        raise ValueError("not the lesson fixture topology")

    masses = {}
    for name, link in links.items():
        center = vec(field(link, "inertial/origin", "xyz"))
        mass = number(field(link, "inertial/mass", "value"))
        axis_values = [number(field(link, "inertial/inertia", k)) for k in ("ixx","iyy","izz")]
        off_diag = [number(field(link, "inertial/inertia", k)) for k in ("ixy","ixz","iyz")]
        if any(off_diag):
            raise ValueError("diagonal teaching fixture only")
        if mass <= 0 or min(axis_values) <= 0 or 2*max(axis_values) >= sum(axis_values):
            raise ValueError("inertial check failed")
        masses[name] = mass, center

    joint = joints["paper_hinge"]
    if joint.attrib.get("type") != "continuous" or joint.find("limit") is not None:
        raise ValueError("only the kinematic continuous fixture is supported")
    if any(doc.find(tag) is not None for tag in ("transmission","ros2_control","gazebo")):
        raise ValueError("unexpected actuation or extension")
    p = vec(field(joint, "origin", "xyz"))
    rpy = vec(field(joint, "origin", "rpy"))
    if any(abs(a-b) > 1e-12 for a,b in zip(rpy, (0,0,pi/2))):
        raise ValueError("fixture only: expected positive quarter-turn yaw")
    u = vec(field(joint, "axis", "xyz"))
    if abs(hypot(*u)-1) > 1e-12:
        raise ValueError("nonunit axis")

    meta = json.loads(sidecar)
    edge = meta.get("missing_edge", {})
    if (meta.get("scope") != "synthetic_tree_only" or meta.get("not_enforced") is not True
            or meta.get("hardware_mapping") != "unknown" or edge.get("status") != "unmodeled"
            or edge.get("type") != "hypothetical_loop_constraint"
            or edge.get("between") != ["lever", "base"]):
        raise ValueError("hypothetical closure evidence is insufficient")

    # Exact action of +90 deg yaw, restricted to this fixture.
    axis_parent = (-u[1],u[0],u[2])
    return {"root": root, "joint_axis_parent": axis_parent, "joint_origin_parent_m": p,
            "masses_with_local_com": masses, "closure_enforced": False}


if __name__ == "__main__":
    d = Path(__file__).parent
    print(json.dumps(validate((d/"toy.urdf").read_text(), (d/"闭链观察.json").read_text()), ensure_ascii=False))

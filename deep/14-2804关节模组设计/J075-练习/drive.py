"""Offline-only paper model for J075."""
from pathlib import Path
from math import isfinite


def expected(ctrl, qvel, gear=-4.0):
    if not all(map(isfinite, (ctrl, qvel, gear))) or gear == 0:
        raise ValueError("nonfinite input or zero paper gear")
    c = max(-0.5, min(0.5, ctrl))
    force = max(-0.3, min(0.3, c))
    return force, gear*force, gear*qvel, gear*force*qvel


def make_model(xml):
    import mujoco
    return mujoco.MjModel.from_xml_string(xml)


def observe(model, ctrl, q=0.0, qvel=0.0):
    import mujoco
    d = mujoco.MjData(model)
    d.qpos[0], d.qvel[0], d.ctrl[0] = q, qvel, ctrl
    mujoco.mj_forward(model, d)
    joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "paper_hinge")
    site = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "probe")
    return {"force": float(d.actuator_force[0]), "tau": float(d.qfrc_actuator[0]),
            "length_velocity": float(d.actuator_velocity[0]),
            "probe": tuple(float(x) for x in d.site_xpos[site]),
            "axis_parent_at_zero": tuple(float(x) for x in d.xaxis[joint]),
            "ctrl_buffer": float(d.ctrl[0])}


if __name__ == "__main__":
    model = make_model(Path(__file__).with_name("toy.xml").read_text())
    for c in (-2, -0.2, 0, 0.2, 2):
        print(c, expected(c, 0.1), observe(model, c, qvel=0.1))

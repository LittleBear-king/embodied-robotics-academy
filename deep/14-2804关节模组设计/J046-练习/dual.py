"""Paper-only dual encoder model, all values synthetic; standard library."""
from dataclasses import dataclass, replace
from fractions import Fraction as F

G = 4


@dataclass(frozen=True)
class Row:
    name: str
    time_s: int
    direction: int
    torque_Nm: F
    motor_unwrapped_rad: F
    output_unwrapped_rad: F
    same_event: bool = True

    @property
    def residual(self):
        return self.motor_unwrapped_rad / G - self.output_unwrapped_rad


DEMO = (
    Row('neg', 0, -1, F(0), F(1, 5), F(1, 25)),
    Row('pos', 0, +1, F(0), F(1, 5), F(0)),
    Row('load', 0, +1, F(3), F(3, 5), F(7, 100)),
    Row('late', 10, +1, F(0), F(1, 5), F(-1, 50)),
    Row('holdout', 5, -1, F(1), F(2, 5), F(7, 100)),
)


def fit(neg, pos, load, late):
    rows = (neg, pos, load, late)
    if not all(r.same_event and r.direction in (-1, 1) for r in rows):
        raise ValueError('missing matched-side or engaged-branch evidence')
    if not (neg.direction == -1 and pos.direction == load.direction == late.direction == 1
            and neg.time_s == pos.time_s == load.time_s == 0
            and neg.torque_Nm == pos.torque_Nm == late.torque_Nm == 0
            and load.torque_Nm > 0 and late.time_s > 0):
        raise ValueError('confounded or missing matched contrast')
    play = pos.residual - neg.residual
    compliance = (load.residual - pos.residual) / load.torque_Nm
    if play < 0 or compliance <= 0:
        raise ValueError('invalid under the toy sign convention')
    return {'offset_rad': (pos.residual + neg.residual) / 2,
            'play_rad': play,
            'compliance_rad_per_Nm': compliance,
            'drift_rad_per_s': (late.residual - pos.residual) / late.time_s}


def check(model, row):
    if not row.same_event or row.direction not in (-1, 1):
        raise ValueError('missing matched-side or engaged-branch evidence')
    predicted = (model['offset_rad'] + row.direction * model['play_rad'] / 2
                 + row.torque_Nm * model['compliance_rad_per_Nm']
                 + row.time_s * model['drift_rad_per_s'])
    return row.residual - predicted


def main():
    trained = fit(*DEMO[:4])
    print('PAPER DATA. No device or calibration authority.')
    for r in DEMO:
        print(r.name, 'residual(rad)', r.residual)
    print({key: str(val) for key, val in trained.items()})
    print('holdout error(rad)', check(trained, DEMO[-1]))
    try:
        fit(DEMO[0], DEMO[1], replace(DEMO[2], time_s=2), DEMO[3])
    except ValueError as exc:
        print('confounded case:', exc)


if __name__ == '__main__':
    main()

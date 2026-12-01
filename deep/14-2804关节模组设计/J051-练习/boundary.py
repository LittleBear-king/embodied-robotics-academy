"""Synthetic bus energy and paper categories only, no circuit or device."""
from dataclasses import dataclass
from math import exp, isfinite, sqrt


@dataclass(frozen=True)
class PaperBus:
    source_V: float = 12.0
    capacitance_F: float = 0.02
    toy_R_ohm: float = 10.0
    fictitious_limit_V: float = 14.0

    def __post_init__(self):
        if not all(isfinite(x) and x > 0 for x in
                   (self.source_V, self.capacitance_F, self.toy_R_ohm, self.fictitious_limit_V)):
            raise ValueError("positive finite model quantities required")


def capacitor_energy(bus, voltage_V):
    if not isfinite(voltage_V) or voltage_V < 0:
        raise ValueError("paper capacitor voltage invalid")
    return bus.capacitance_F * voltage_V**2 / 2


def after_return(bus, start_V, returned_J, externally_absorbed_J):
    start_J = capacitor_energy(bus, start_V)
    if not (isfinite(returned_J) and isfinite(externally_absorbed_J)
            and 0 <= externally_absorbed_J <= returned_J):
        raise ValueError("invalid net return-only budget")
    final = sqrt(2 * (start_J + returned_J - externally_absorbed_J) / bus.capacitance_F)
    return final, "above_paper_boundary" if final > bus.fictitious_limit_V else "within_paper_boundary"


def charge_trace(bus, elapsed_s):
    if not isfinite(elapsed_s) or elapsed_s < 0:
        raise ValueError("invalid synthetic elapsed time")
    voltage = bus.source_V * (1 - exp(-elapsed_s / (bus.toy_R_ohm * bus.capacitance_F)))
    return voltage, bus.source_V - voltage


def input_category(bus, polarity, source_matches, elapsed_s=None, evidence_matches=False):
    if polarity not in (-1, 1) or not source_matches:
        return "input_identity_unverified"
    if polarity < 0:
        return "reverse_polarity_outside_model"
    if elapsed_s is None or not evidence_matches:
        return "precharge_evidence_missing"
    voltage, delta = charge_trace(bus, elapsed_s)
    return "paper_delta_reduced" if delta <= bus.source_V / 10 else "precharge_transient"


if __name__ == '__main__':
    b = PaperBus()
    delta_E = capacitor_energy(b, 14) - capacitor_energy(b, 12)
    print("SYNTHETIC ONLY", 'energy gap J', delta_E)
    for sink in (0, 0.6):
        print('return, external sink J', sink, after_return(b, 12, 0.8, sink))
    for t in (0.0, 0.2, 0.6):
        print('time', t, 'bus and difference V', charge_trace(b, t),
              input_category(b, 1, True, t, True))
    print(input_category(b, -1, True))

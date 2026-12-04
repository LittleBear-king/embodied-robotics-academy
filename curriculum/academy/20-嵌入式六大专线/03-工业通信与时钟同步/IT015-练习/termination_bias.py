from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product

RTERM = F(120)
SUPPLY = F(33, 10)
BIASED = (SUPPLY, F(940))
DRIVE_POSITIVE = (F(12, 5), F(24))
DRIVE_NEGATIVE = (-DRIVE_POSITIVE[0], DRIVE_POSITIVE[1])
MINIMUM_IDLE = F(18, 100)


@dataclass(frozen=True)
class Network:
    main_path: tuple
    terminations: tuple  # (synthetic position, resistance)
    bias: tuple = ()  # (signed difference source, differential series resistance)


def two_endpoint_model(network):
    path = network.main_path
    if len(path) < 2 or len(set(path)) != len(path):
        return 'unknown_topology'
    expected = {path[0], path[-1]}
    actual = tuple(where for where, _ in network.terminations)
    return 'two_endpoints' if len(actual) == 2 and set(actual) == expected else 'reference_layout_mismatch'


def effective(resistors):
    resistors = tuple(resistors)
    if any(x <= 0 for x in resistors):
        raise ValueError('classroom resistor must be positive')
    conductance = sum(F(1, x) for x in resistors)
    return 1 / conductance if conductance else None


def termination_eq(network):
    return effective(r for _, r in network.terminations)


def voltage(network, drives):
    """The classroom linear differential projection, not a hardware model."""
    if drives is None:
        return 'driver_state_unknown', None
    if len(drives) > 1:
        return 'exclusive_drive_conflict', None

    branches = network.bias + drives
    termination = termination_eq(network)
    if any(r <= 0 for _, r in branches):
        raise ValueError('source branch resistance must be positive')
    g_t = F(1, termination) if termination is not None else F(0)
    g_all = g_t + sum(F(1, r) for _, r in branches)
    if g_all == 0:
        return 'released_difference_undefined', None
    current_terms = sum(F(v, r) for v, r in branches)
    mode = 'active_one' if drives else 'released_biased' if network.bias else 'released_zero_difference'
    return mode, current_terms / g_all


def idle_bounds(supply, up, down, terminators):
    if not terminators:
        raise ValueError('bounded example requires at least one cross-line branch')
    if not 0 <= supply[0] <= supply[1] or any(
            not 0 < lo <= hi for lo, hi in (up, down, *terminators)):
        raise ValueError('invalid classroom bound')
    low = effective(pair[0] for pair in terminators)
    high = effective(pair[1] for pair in terminators)
    return (F(supply[0]) * low / (up[1] + low + down[1]),
            F(supply[1]) * high / (up[0] + high + down[0]))


def positive_check(bounds, threshold=MINIMUM_IDLE):
    if bounds is None:
        return 'unknown'
    if bounds[0] >= threshold:
        return 'guaranteed'
    if bounds[1] < threshold:
        return 'below'
    return 'undetermined'


def reflection(z0, local_end):
    """One ideal boundary only. None represents its open-end limit."""
    if z0 <= 0 or (local_end is not None and local_end < 0):
        raise ValueError('invalid ideal boundary')
    if local_end is None:
        return F(1)
    return F(local_end - z0, local_end + z0)


def travel_ns(meters, meters_per_second):
    return F(meters * 10**9, meters_per_second)


def run():
    total = 0

    def check(label, observed, expected):
        nonlocal total
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        total += 1

    path = ('A', 'B', 'C')
    ends = Network(path, (('A', RTERM), ('C', RTERM)), (BIASED,))
    moved = Network(path, (('A', RTERM), ('B', RTERM)), (BIASED,))
    doubled_at_a = Network(path, (('A', RTERM), ('A', RTERM)), (BIASED,))
    one = Network(path, (('A', RTERM),), (BIASED,))
    extra = Network(path, tuple((p, RTERM) for p in path), (BIASED,))
    double_bias = Network(path, ends.terminations, (BIASED, BIASED))
    unpowered = Network(path, ends.terminations)
    no_ends = Network(path, (), (BIASED,))
    nothing = Network(path, ())
    check('proper end positions', two_endpoint_model(ends), 'two_endpoints')
    check('wrong positions with identical direct-current equivalent',
          (two_endpoint_model(moved), termination_eq(moved)), ('reference_layout_mismatch', 60))
    check('duplicate at the same physical node still wrong',
          (two_endpoint_model(doubled_at_a), termination_eq(doubled_at_a)), ('reference_layout_mismatch', 60))
    check('unknown geometry not inferred from resistance',
          two_endpoint_model(Network((), ends.terminations, ends.bias)), 'unknown_topology')
    check('one, two, three and open terminal loads',
          tuple(termination_eq(n) for n in (one, ends, extra, nothing)), (120, 60, 40, None))
    check('known end case', voltage(ends, ()), ('released_biased', F(99, 500)))
    check('wrong layout still same DC point', voltage(moved, ()), voltage(ends, ()))
    check('two bias sources vs one terminal',
          tuple(voltage(n, ())[1] for n in (double_bias, one)), (F(99, 265), F(99, 265)))
    check('third termination reduces idle bias', voltage(extra, ()), ('released_biased', F(33, 245)))
    check('ideal bias with no terminating load', voltage(no_ends, ()), ('released_biased', F(33, 10)))
    check('resistors constrain difference, not absolute reference', voltage(unpowered, ()), ('released_zero_difference', 0))
    check('floating difference not zero', voltage(nothing, ()), ('released_difference_undefined', None))
    check('unconfirmed release ignores tempting steady sign', voltage(ends, None), ('driver_state_unknown', None))
    check('single positive drive no bias', voltage(unpowered, (DRIVE_POSITIVE,)), ('active_one', F(12, 7)))
    check('same positive sign has two compatible states',
          (voltage(ends, ())[1] > 0, voltage(ends, (DRIVE_POSITIVE,))[1] > 0), (True, True))
    check('active drive and retained bias both enter conductance',
          voltage(ends, (DRIVE_POSITIVE,)), ('active_one', F(2919, 1675)))
    check('negative drive with positive bias', voltage(ends, (DRIVE_NEGATIVE,)), ('active_one', F(-2721, 1675)))
    check('simultaneous drive not assigned a normal state',
          voltage(ends, (DRIVE_NEGATIVE, DRIVE_POSITIVE)), ('exclusive_drive_conflict', None))

    one_loop_amps = SUPPLY / (470 + 60 + 470)
    check('separate loop current', one_loop_amps, F(33, 10000))
    check('each equal end branch shares half that current', F(99, 500) / 120, F(33, 20000))
    check('symmetric positive and negative line voltages',
          (SUPPLY - 470 * one_loop_amps, 470 * one_loop_amps), (F(1749, 1000), F(1551, 1000)))
    check('aggregate terminal power in watts', F(99, 500) * one_loop_amps, F(3267, 5000000))
    domains = ((3, F(18, 5)), (450, 490), (450, 490), (114, 126), (114, 126))
    bounds = idle_bounds(*domains[:3], domains[3:])
    check('positive idle envelope', bounds, (F(171, 1037), F(126, 535)))
    corners = [supply * load / (up + down + load)
               for supply, up, down, a, b in product(*domains)
               for load in (effective((a, b)),)]
    check('closed form agrees with all 32 corners', (len(corners), min(corners), max(corners)), (32, *bounds))
    check('nominal pass and bounded uncertainty are different',
          (positive_check((F(99, 500), F(99, 500))), positive_check(bounds)), ('guaranteed', 'undetermined'))
    check('extra load fails classroom threshold', positive_check((F(33, 245), F(33, 245))), 'below')
    check('boundary inclusive', positive_check((MINIMUM_IDLE, MINIMUM_IDLE)), 'guaranteed')
    check('undefined input not treated as zero', positive_check(None), 'unknown')
    check('isolated matched, open, lower load, short cases',
          tuple(reflection(120, z) for z in (120, None, 60, 0)), (0, 1, F(-1, 3), -1))
    check('one-way and round trip synthetic propagation',
          (travel_ns(8, 200_000_000), 2 * travel_ns(8, 200_000_000)), (40, 80))

    for name, callback in (
        ('invalid zero-ohm parallel-list entry', lambda: effective((0,))),
        ('invalid negative source branch', lambda: voltage(Network(path, (), ((SUPPLY, -1),)), ())),
        ('invalid characteristic impedance', lambda: reflection(0, 120)),
        ('invalid reversed supply interval', lambda: idle_bounds((4, 3), (1, 2), (1, 2), ((114, 126),))),
    ):
        try:
            callback()
        except ValueError:
            check(name, 'rejected', 'rejected')
        else:
            raise AssertionError(name)
    print(f'PASS: {total} deterministic checks')


if __name__ == '__main__':
    run()

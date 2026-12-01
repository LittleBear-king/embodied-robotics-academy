"""Synthetic discrete-time timing view, no hardware or controller."""
import cmath
import math

FS = 80
TAPS = (0.25, 0.25, 0.25, 0.25)
TRACE_N = 160


def validate_times(times, fs, tol=1e-9):
    times = tuple(times)
    if len(times) < 2 or not (math.isfinite(fs) and fs > 0 and math.isfinite(tol) and tol >= 0):
        raise ValueError('insufficient or invalid timebase')
    if not all(math.isfinite(t) for t in times):
        raise ValueError('nonfinite timestamp')
    if not all(b > a and abs((b - a) - 1 / fs) <= tol for a, b in zip(times, times[1:])):
        raise ValueError('gap, reorder, duplicate or jitter outside this model')


def synthetic(frequency, *, fs=FS):
    times = tuple(i / fs for i in range(TRACE_N))
    tone = tuple(math.cos(2 * math.pi * frequency * t) for t in times)
    return times, tone


def measured_ratio(times, reference, observed, frequency, *, fs=FS):
    if len(times) != len(reference) or len(times) != len(observed):
        raise ValueError('unpaired samples')
    validate_times(times, fs)
    if not (0 < frequency < fs / 2):
        raise ValueError('DC and Nyquist cannot identify phase here')
    cycles = len(times) * frequency / fs
    if not math.isclose(cycles, round(cycles), abs_tol=1e-9, rel_tol=0):
        raise ValueError('coherence required for this simple estimator')

    def project(signal):
        return sum(x * cmath.exp(-2j * math.pi * frequency * t)
                   for x, t in zip(signal, times))

    denom = project(reference)
    if abs(denom) < 1e-12:
        raise ValueError('reference has no observable tone')
    return project(observed) / denom


def sample_output(values, delay_samples=0):
    if len(values) < len(TAPS) + delay_samples or delay_samples < 0:
        raise ValueError('invalid synthetic periodic-block delay')
    # Intentional periodic steady-state record, not zero padding or streaming.
    return tuple(sum(tap * values[(n - k - delay_samples) % len(values)]
                     for k, tap in enumerate(TAPS)) for n in range(len(values)))


def report(frequency, delay_samples=1):
    times, original = synthetic(frequency)
    h = measured_ratio(times, original, sample_output(original, delay_samples), frequency)
    return (abs(h), None if abs(h) < 1e-12 else math.degrees(cmath.phase(h)))


if __name__ == '__main__':
    print('OFFLINE SYNTHETIC periodic-block laboratory only.')
    for frequency in (5, 10, 20):
        print(frequency, 'Hz:', report(frequency))

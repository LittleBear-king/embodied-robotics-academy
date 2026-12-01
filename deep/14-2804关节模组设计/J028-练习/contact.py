"""Synthetic elastic line contact and condition-tagged lubrication evidence."""
from dataclasses import dataclass
from math import hypot, isfinite, pi, sqrt


@dataclass(frozen=True)
class Hertz:
    effective_radius_m: float
    reduced_modulus_pa: float
    line_load_n_per_m: float
    half_width_m: float
    peak_pa: float
    local_screen: bool


def line_contact(load_n, length_m, r1_m, r2_m, e1_pa, nu1, e2_pa, nu2):
    values = load_n,length_m,r1_m,r2_m,e1_pa,nu1,e2_pa,nu2
    if not all(isfinite(v) for v in values):
        raise ValueError("finite inputs required")
    if min(load_n,length_m,r1_m,e1_pa,e2_pa) <= 0 or r2_m == 0:
        raise ValueError("positive load, length and moduli, signed mating radius")
    if not (-1 < nu1 < .5 and -1 < nu2 < .5):
        raise ValueError("outside isotropic elastic parameter domain")
    curvature = 1/r1_m + 1/r2_m
    # Near cancellation is explicitly outside this small-patch teaching model.
    if curvature <= .01 * max(abs(1/r1_m), abs(1/r2_m)):
        raise ValueError("near-conformal or invalid relative curvature")
    radius = 1/curvature
    modulus = 1/((1-nu1**2)/e1_pa + (1-nu2**2)/e2_pa)
    line_load = load_n/length_m
    b = sqrt(4*line_load*radius/(pi*modulus))
    peak = 2*line_load/(pi*b)
    # Heuristic smallness check only; it does not verify yield or line uniformity.
    return Hertz(radius,modulus,line_load,b,peak,b < .05*min(r1_m,abs(r2_m),length_m))


BASE = (120.,.008,.008,.012,200e9,.30,210e9,.29)


@dataclass(frozen=True)
class Context:
    composition: str
    position: str
    bulk_temperature_c: float
    speed_tag: str


@dataclass(frozen=True)
class FilmEvidence:
    scope: Context
    local_min_um: float
    rms_a_um: float
    rms_b_um: float


@dataclass(frozen=True)
class Particles:
    scope: Context
    size_um: float
    detection_limit_um: float
    sampled_region: str


BASE_CONTEXT = Context("synthetic-oil-v1", "mid-face", 45, "steady-demo")


def evidence(film, particles, requested):
    if film is None or film.scope != requested:
        return {"film_status":"no_matched_film_evidence", "pollution_status":"unassessed"}
    vs = film.local_min_um, film.rms_a_um, film.rms_b_um
    if not all(isfinite(v) for v in vs) or min(vs) <= 0:
        raise ValueError("positive local minimum thickness and RMS roughness required")
    result = {"film_status":"ratio_only", "lambda":vs[0]/hypot(*vs[1:])}
    if particles is None or particles.scope != requested or particles.sampled_region != "representative-demo":
        return result | {"pollution_status":"unassessed"}
    pv = particles.size_um, particles.detection_limit_um
    if not all(isfinite(v) for v in pv) or min(pv) <= 0:
        raise ValueError("positive detection limit and observed particle size required")
    if particles.size_um < particles.detection_limit_um:
        return result | {"pollution_status":"below_detection_unresolved"}
    label = "particle_scale_review" if particles.size_um >= film.local_min_um else "observed_smaller_not_clearance_proof"
    return result | {"pollution_status":label, "particle_film_ratio":particles.size_um/film.local_min_um}


if __name__ == "__main__":
    for name,p in (("two convex",BASE),("double line load",(240.,)+BASE[1:]),
                   ("concave counterface",BASE[:3]+(-.012,)+BASE[4:])):
        print(name,line_contact(*p))
    film = FilmEvidence(BASE_CONTEXT,.6,.15,.20)
    print(evidence(film, Particles(BASE_CONTEXT,2.,.3,"representative-demo"), BASE_CONTEXT))
    print(evidence(film, None, BASE_CONTEXT))
    print(evidence(film, None, Context("synthetic-oil-v1","mid-face",60,"steady-demo")))

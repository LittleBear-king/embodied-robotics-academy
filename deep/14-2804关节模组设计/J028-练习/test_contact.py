import math
import unittest
from dataclasses import replace
from contact import BASE, BASE_CONTEXT, FilmEvidence, Particles, evidence, line_contact


class ContactTests(unittest.TestCase):
    def test_curvature_and_units(self):
        ext = line_contact(*BASE)
        self.assertAlmostEqual(ext.effective_radius_m,.0048)
        self.assertEqual(ext.line_load_n_per_m,15000)
        self.assertGreater(ext.peak_pa,300e6)
        self.assertTrue(ext.local_screen)
        concave = line_contact(*BASE[:3],-.012,*BASE[4:])
        self.assertAlmostEqual(concave.effective_radius_m,.024)
        self.assertLess(concave.peak_pa,ext.peak_pa)

    def test_independent_load_by_quadrature(self):
        h = line_contact(*BASE)
        n = 20000
        dx = 2*h.half_width_m/n
        profile_sum = sum(h.peak_pa*math.sqrt(1-((-h.half_width_m+(i+.5)*dx)/h.half_width_m)**2)
                          for i in range(n))
        self.assertAlmostEqual(profile_sum*dx*BASE[1],BASE[0],delta=.0001)

    def test_scaling_in_load_and_effective_length(self):
        h = line_contact(*BASE)
        four = line_contact(480.,*BASE[1:])
        small_length = line_contact(BASE[0],.002,*BASE[2:])
        for other in (four,small_length):
            self.assertAlmostEqual(other.half_width_m/h.half_width_m,2)
            self.assertAlmostEqual(other.peak_pa/h.peak_pa,2)

    def test_model_refuses_bad_inputs(self):
        for args in ((-1.,)+BASE[1:],BASE[:3]+(-.008,)+BASE[4:],
                     BASE[:3]+(-.00801,)+BASE[4:],BASE[:2]+(float("nan"),)+BASE[3:]):
            with self.assertRaises(ValueError):
                line_contact(*args)
        self.assertFalse(line_contact(BASE[0],.0001,*BASE[2:]).local_screen)

    def test_ratio_and_evidence_identity(self):
        f = FilmEvidence(BASE_CONTEXT,.6,.15,.20)
        p = Particles(BASE_CONTEXT,2.,.3,"representative-demo")
        self.assertAlmostEqual(evidence(f,p,BASE_CONTEXT)["lambda"],2.4)
        self.assertEqual(evidence(f,p,BASE_CONTEXT)["pollution_status"],"particle_scale_review")
        self.assertEqual(evidence(f,p,replace(BASE_CONTEXT,bulk_temperature_c=60))["film_status"],
                         "no_matched_film_evidence")
        self.assertEqual(evidence(f,replace(p,sampled_region="unknown"),BASE_CONTEXT)["pollution_status"],
                         "unassessed")

    def test_contamination_threshold_is_evidence_not_approval(self):
        f = FilmEvidence(BASE_CONTEXT,.6,.15,.20)
        p = Particles(BASE_CONTEXT,.4,.3,"representative-demo")
        self.assertEqual(evidence(f,p,BASE_CONTEXT)["pollution_status"],"observed_smaller_not_clearance_proof")
        self.assertEqual(evidence(f,replace(p,size_um=.25),BASE_CONTEXT)["pollution_status"],
                         "below_detection_unresolved")
        self.assertEqual(evidence(f,None,BASE_CONTEXT)["pollution_status"],"unassessed")

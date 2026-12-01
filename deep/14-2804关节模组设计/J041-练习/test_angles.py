from dataclasses import replace
from fractions import Fraction as Q
import unittest
from angles import (MOTOR_TRUTH,OUTPUT_TRUTH,M_AXIS,O_AXIS,MOD,
                    traces,decode,electrical_turn,pair)


class AnglesTest(unittest.TestCase):
    def setUp(self):
        self.m=traces(MOTOR_TRUTH,M_AXIS)
        self.o=traces(OUTPUT_TRUTH,O_AXIS)

    def test_independent_turn_anchor_mechanical_and_signed_output(self):
        self.assertEqual(self.m[5].count,612)
        self.assertEqual(self.o[5].count,3278)
        self.assertEqual(decode(self.m,M_AXIS,0,60),tuple(Q(x,MOD) for x in MOTOR_TRUTH))
        self.assertEqual(decode(self.o,O_AXIS,0,60),tuple(Q(x,MOD) for x in OUTPUT_TRUTH))
        self.assertEqual(decode(self.m,M_AXIS,MOD,60)[0],1)

    def test_electrical_residue_contains_no_multiturn_information(self):
        self.assertEqual(electrical_turn(Q(1,8)),Q(29,32))
        self.assertEqual(electrical_turn(Q(1,8)),electrical_turn(Q(1,8)+Q(1,7)))
        self.assertEqual(electrical_turn(Q(1,8)),electrical_turn(Q(9,8)))

    def test_residual_reverses_without_electric_phase_becoming_output(self):
        rows=pair(self.m,self.o)
        self.assertEqual([r[4]*MOD for r in rows],[0,0,-4,-4,-4,-4,4,4])
        self.assertEqual(rows[5][1],Q(9,8))
        self.assertNotEqual(rows[5][2],rows[5][3])

    def test_half_turn_and_external_bound_refusal(self):
        opposite=replace(self.m[1],count=(self.m[0].count+2048)%MOD)
        with self.assertRaises(ValueError):
            decode((self.m[0],opposite),M_AXIS,0,Q("102.4"))
        with self.assertRaises(ValueError):
            decode((self.m[0],opposite),M_AXIS,0,60)
        with self.assertRaises(ValueError):
            decode(self.m[::2],M_AXIS,0,60)

    def test_misalignment_and_wrong_session_are_not_residual(self):
        late=tuple(replace(v,t_ms=v.t_ms+1) for v in self.o)
        with self.assertRaises(ValueError):
            pair(self.m,late)
        bad=tuple(replace(v,session="other") for v in self.o)
        with self.assertRaises(ValueError):
            pair(self.m,bad)

    def test_invalid_anchor_or_port_mix(self):
        with self.assertRaises(ValueError):
            decode(self.m,M_AXIS,2,60)
        with self.assertRaises(ValueError):
            decode(self.o,M_AXIS,0,60)

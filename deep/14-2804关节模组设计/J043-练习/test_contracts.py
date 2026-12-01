from dataclasses import replace
from fractions import Fraction as Q
import unittest
from contracts import CARRIERS,identify,binary_gray,sample_ssi,sample_spi,sample_pwm


class BoardTest(unittest.TestCase):
    def test_same_printed_label_independent_carrier_contract(self):
        self.assertEqual({b.data_symbol for b in CARRIERS},{"port-Q"})
        self.assertEqual([identify(c) for c in CARRIERS],["SSI","SPI","PWM"])
        with self.assertRaises(ValueError):
            identify(replace(CARRIERS[0],clock_symbol="port-T"))
        with self.assertRaises(ValueError):
            identify(replace(CARRIERS[0],revision="unseen"))

    def test_paper_bits_gray_and_binary_are_not_interchangeable(self):
        a,b,_=CARRIERS
        self.assertEqual(sample_ssi(a,"011111111110","complete")["cycle"],Q(341,1024))
        self.assertEqual(sample_spi(b,"010101010100",True,"prealigned-fixture")["cycle"],Q(341,1024))
        self.assertNotEqual(int("0111111111",2),341)
        self.assertEqual(binary_gray(int("0111111111",2)),341)

    def test_invalid_serial_state_suppresses_position(self):
        a,b,_=CARRIERS
        self.assertEqual(sample_ssi(a,"011111111111","complete")["status"],"invalid_sample_or_parity")
        self.assertEqual(sample_spi(b,"010101010101",True,"prealigned-fixture")["status"],
                         "paper_device_status_not_ready")
        with self.assertRaises(ValueError):
            sample_ssi(a,"011111111110","partial")
        with self.assertRaises(ValueError):
            sample_spi(b,"010101010100",False,"prealigned-fixture")

    def test_clock_or_framing_label_cannot_select_protocol(self):
        a,b,d=CARRIERS
        for thunk in (lambda:sample_spi(a,"010101010100",True,"prealigned-fixture"),
                      lambda:sample_ssi(b,"011111111110","complete"),
                      lambda:sample_pwm(a,250,1000)):
            with self.assertRaises(ValueError):
                thunk()

    def test_pwm_uses_coincident_period_instead_of_only_high_width(self):
        d=CARRIERS[2]
        a,b=[sample_pwm(d,250,p) for p in (1000,900)]
        self.assertEqual(a["cycle"],Q(1,6))
        self.assertEqual(b["cycle"],Q(11,54))
        self.assertNotEqual(a,b)
        self.assertEqual(sample_pwm(d,250,800)["status"],"invalid_time_window")
        self.assertEqual(sample_pwm(d,250,1000,False)["status"],"invalid_time_window")
        self.assertEqual(sample_pwm(d,100,1000)["status"],"outside_paper_duty_model")

    def test_exhaustive_gray_inverse_and_spi_endpoints(self):
        for q in range(1024):
            self.assertEqual(binary_gray(q^(q>>1)),q)
        b=CARRIERS[1]
        self.assertEqual(sample_spi(b,"000000000000",True,"prealigned-fixture")["cycle"],0)
        self.assertEqual(sample_spi(b,"111111111100",True,"prealigned-fixture")["cycle"],Q(1023,1024))

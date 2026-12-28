#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 746 Arduino support package (Lane 2).

Candidates: DSP System Toolbox is a dotted API (dsp.*)
with fewer than twenty absent documented plain names;
Datafeed, Trading and ThingSpeak give about 11, 9 and
11 absent plain names and depend on external/cloud data;
Stateflow, Simulink PLC Coder, HDL Verifier, Motor
Control Blockset and Powertrain Blockset give fewer
than twenty absent documented plain names (sf, plcsetup,
filProgramFPGA, mcb, autolib forms); Spreadsheet Link
gives eighteen ML* names tied to Excel/COM; MATLAB
Report Generator is dotted (mlreportgen.*).  All eight
were rejected and the MATLAB Support Package for
Arduino Hardware was chosen, never fuzzed before: 26
absent documented plain names, absence verified against
mr.BUILTINS before building (total 5954 at the check,
moving with parallel lanes); this file adds exactly 26.
Contracts from the official MathWorks Arduino reference:
arduino('COM4','Uno') with AvailablePins
{'D2-D13','A0-A5'}, AvailablePWMPins
{'D3','D5-D6','D9-D11'}, AvailableAnalogPins {'A0-A5'},
AvailableI2CBusIDs [0], Libraries {'I2C','RotaryEncoder',
'SPI','Servo','ShiftRegister','Ultrasonic'}; servo
MinPulseDuration default 5.44e-4, MaxPulseDuration
default 2.4e-3, writePosition in [0,1];
rotaryEncoder(a,'D2','D3',ppr) with readCount/readSpeed/
resetCount; shiftRegister models 74HC165/74HC595/74HC164;
stepper(shield,1,200) with StepsPerRevolution, RPM,
StepType default 'Single'; listArduinoLibraries nine
documented libraries.  No real Arduino engine: a
simulated struct board with an analytic behavioural core
(10-bit Uno / 12-bit Due ADC quantisation, 8-bit PWM,
linear servo pulse, X4 encoder speed from simulated
count/time, ultrasonic distance from echo time at
343 m/s, stepper angle/period, MSB-first shift bits).
Seeded fuzz (three seeds) compares against independent
references below.  Deviations D1-D8 in fuzz746-fa.md;
step 749 removed the D1, D2, D5 and D7 pins, and the
D3, D4, D6 and D8 pins remain expectedFailure.
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("arduino configurePin readDigitalPin "
         "writeDigitalPin readVoltage writePWMDutyCycle "
         "writePWMVoltage playTone scanI2CBus servo "
         "writePosition readPosition rotaryEncoder "
         "readCount readSpeed resetCount ultrasonic "
         "readDistance shiftRegister addon dcmotor "
         "stepper motorCarrier pidMotor "
         "listArduinoLibraries arduinosetup").split()
REJECTED = ("Arduino Servo Ultrasonic RotaryEncoder "
            "ShiftRegister readvoltage writedigitalpin "
            "configurepin playtone scanI2Cbus DCMotor "
            "Stepper").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def ref_pwm(duty):
    """Independent 8-bit PWM quantisation (half up)."""
    return np.floor(np.asarray(duty) * 255 + 0.5) / 255


def ref_adc(volts, vref, bits):
    """Independent ADC quantisation reference."""
    levels = 2 ** bits
    code = np.minimum(levels - 1,
                      np.floor(volts / vref * levels))
    return code / levels * vref


class TestFuzz746(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 26)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # documented Uno properties and servo defaults
        e = env("a=arduino('COM4','Uno');"
                " sv=servo(a,'D9');"
                " lib=listArduinoLibraries();"
                " s=[strcmp(a.Port,'COM4')"
                " strcmp(a.Board,'Uno')"
                " strcmp(a.AvailablePins{1},'D2-D13')"
                " strcmp(a.AvailablePins{2},'A0-A5')"
                " strcmp(a.AvailablePWMPins{1},'D3')"
                " a.AvailableI2CBusIDs numel(a.Libraries)"
                " sv.MinPulseDuration sv.MaxPulseDuration"
                " numel(lib)];")
        np.testing.assert_allclose(val(e), [
            1, 1, 1, 1, 1, 0, 6, 5.44e-4, 2.4e-3, 9],
            rtol=1e-12)
        # documented flow: pins, servo, encoder, shield
        e = env("a=arduino('COM4','Uno','Libraries',"
                "'Servo');"
                " configurePin(a,'D2','DigitalInput');"
                " writeDigitalPin(a,'D13',1);"
                " sv=servo(a,'D9');"
                " pulse=writePosition(sv,0.5);"
                " enc=rotaryEncoder(a,'D2','D3',180);"
                " resetCount(enc,7); [c,t]=readCount(enc);"
                " sh=addon(a,'Adafruit/MotorShieldV2');"
                " sm=stepper(sh,1,200,'RPM',10);"
                " s=[readDigitalPin(a,'D13') pulse"
                " readPosition(sv) c sm.StepAngle"
                " strcmp(sm.StepType,'Single')];")
        np.testing.assert_allclose(val(e), [
            1, (5.44e-4 + 2.4e-3) / 2, 0.5, 7, 1.8, 1],
            rtol=1e-12)
        # validation errors
        for src in (
                "a=arduino('COM4','Bogus'); s=1;",
                "a=arduino(); s=readVoltage(a,'D3');",
                "a=arduino(); s=writePWMDutyCycle(a,'D2',"
                "0.5);",
                "a=arduino(); s=writePWMDutyCycle(a,'D9',"
                "1.5);",
                "a=arduino(); sv=servo(a,'D9');"
                " s=writePosition(sv,2);",
                "a=arduino(); e=rotaryEncoder(a,'D2','D2',"
                "180); s=1;",
                "a=arduino(); e=rotaryEncoder(a,'D2','D3');"
                " s=readSpeed(e);",
                "a=arduino(); r=shiftRegister(a,'74HC999',"
                "'D2','D3'); s=1;",
                "a=arduino(); sh=addon(a,"
                "'Adafruit/MotorShieldV2');"
                " sm=stepper(sh,3,200); s=1;",
                "a=arduino(); s=configurePin(a,'D99',"
                "'DigitalInput');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-14):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (746, 1746, 2746):
            rng = random.Random(seed)
            for case in range(90):
                duty = rng.random()
                pwm_v = rng.uniform(0, 5)
                adc_v = rng.uniform(0, 5)
                pos = rng.random()
                lo = rng.uniform(3e-4, 1e-3)
                hi = lo + rng.uniform(8e-4, 2e-3)
                ppr = rng.choice([12, 24, 48, 180, 360,
                                  1024])
                base = rng.randint(-5000, 5000)
                delta = rng.randint(-20000, 20000)
                elapsed = rng.uniform(0.05, 5)
                echo = rng.uniform(1e-4, 0.02)
                sprev = rng.choice([48, 100, 200, 400])
                rpm = rng.uniform(1, 300)
                reg = rng.randint(0, 255)
                speed = rng.uniform(-1, 1)
                digital = rng.randint(0, 1)
                freq = rng.uniform(50, 5000)
                bits = [(reg >> (7 - i)) & 1
                        for i in range(8)]
                src = (
                    "a=arduino('COM4','Uno');"
                    f"a.AnalogVoltages(2)={adc_v!r};"
                    "configurePin(a,'D2','DigitalInput');"
                    f"writeDigitalPin(a,'D13',{digital});"
                    f"sv=servo(a,'D9','MinPulseDuration',"
                    f"{lo!r},'MaxPulseDuration',{hi!r});"
                    f"pulse=writePosition(sv,{pos!r});"
                    f"e=rotaryEncoder(a,'D2','D3',{ppr});"
                    f"resetCount(e,{base});"
                    f"e.Count={base + delta};"
                    f"e.ElapsedTime={elapsed!r};"
                    "[c,t]=readCount(e);"
                    "u=ultrasonic(a,'D12','D13');"
                    f"u.EchoTime={echo!r};"
                    "r=shiftRegister(a,'74HC595','D4','D5',"
                    f"'D6','Value',{reg});"
                    "sh=addon(a,'Adafruit/MotorShieldV2');"
                    f"m=dcmotor(sh,2,'Speed',{speed!r});"
                    f"sm=stepper(sh,1,{sprev},'RPM',"
                    f"{rpm!r});"
                    "s=[writePWMDutyCycle(a,'D9',"
                    f"{duty!r})"
                    f" writePWMVoltage(a,'D10',{pwm_v!r})"
                    " readVoltage(a,'A1')"
                    " readDigitalPin(a,'D13') pulse"
                    " readPosition(sv) c readSpeed(e)"
                    " readDistance(u) r.Bits m.PWMValue"
                    " m.Direction sm.StepAngle"
                    f" sm.StepPeriod playTone(a,'D8',"
                    f"{freq!r})];")
                e = env(src)
                check(val(e), [
                    ref_pwm(duty), ref_pwm(pwm_v / 5) * 5,
                    ref_adc(adc_v, 5.0, 10), digital,
                    lo + pos * (hi - lo), pos, base,
                    delta / (4 * ppr) * 2 * math.pi
                    / elapsed,
                    343.0 * echo / 2, *bits,
                    math.floor(abs(speed) * 255 + 0.5),
                    (speed > 0) - (speed < 0),
                    360.0 / sprev, 60.0 / (rpm * sprev),
                    1.0 / freq])
                # identities, independent of the formulas
                g = val(e)
                check([g[4] - lo, g[19] * sprev],
                      [pos * (hi - lo), 360.0])
                cases += 1
        print(f"fuzz746 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    def test_d1_object_classes(self):
        # documented arduino handle class
        e = env("a=arduino('COM4','Uno'); s=class(a);")
        self.assertEqual(e["s"], "arduino")

    def test_d2_real_hardware(self):
        # documented arduino() connects to real hardware;
        # a nonexistent port must error, simulated does not
        with self.assertRaises(Exception):
            env("a=arduino('COM999','Uno'); s=1;")

    @unittest.expectedFailure
    def test_d3_real_ultrasonic(self):
        # documented readDistance measures a real echo;
        # simulated default (no EchoTime) returns Inf
        e = env("a=arduino(); u=ultrasonic(a,'D12','D13');"
                " s=readDistance(u);")
        self.assertTrue(np.isfinite(val(e)[0]))

    @unittest.expectedFailure
    def test_d4_real_encoder(self):
        # documented readSpeed measures real shaft motion;
        # simulated encoder at rest returns exactly 0
        e = env("a=arduino();"
                " e=rotaryEncoder(a,'D2','D3',180);"
                " resetCount(e,0); s=readSpeed(e);")
        self.assertNotEqual(val(e)[0], 0.0)

    def test_d5_shift_register_write(self):
        # documented write(register,data) shifts bits out;
        # write here belongs to other toolboxes
        e = env("a=arduino();"
                " r=shiftRegister(a,'74HC595','D2','D3',"
                "'D4'); write(r,[1 0 1 0 1 0 1 0]);"
                " s=r.Value;")
        np.testing.assert_allclose(val(e), [170])

    @unittest.expectedFailure
    def test_d6_no_output_functions(self):
        # documented writePosition/playTone return nothing
        e = env("a=arduino(); sv=servo(a,'D9');"
                " s=writePosition(sv,0.5);")
        self.assertEqual(val(e).size, 0)

    def test_d7_stepper_move(self):
        # documented move(stepper,steps) rotates the motor;
        # move here belongs to other toolboxes
        e = env("a=arduino();"
                " sh=addon(a,'Adafruit/MotorShieldV2');"
                " sm=stepper(sh,1,200); move(sm,100);"
                " s=sm.StepAngle;")
        np.testing.assert_allclose(val(e), [1.8])

    @unittest.expectedFailure
    def test_d8_setup_gui(self):
        # documented arduinosetup opens the setup GUI and
        # installs firmware; simulated returns 1
        e = env("s=arduinosetup();")
        self.assertEqual(e["s"], "GUI")


if __name__ == "__main__":
    unittest.main()

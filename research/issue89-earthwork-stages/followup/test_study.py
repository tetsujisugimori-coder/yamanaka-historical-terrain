import math
import unittest
from study import scenarios, soil, sensitivity, stl_measure


class Contract(unittest.TestCase):
    def test_same_finished_volume(self):
        result = scenarios(252.62046875, 242.98990625)
        self.assertAlmostEqual(sum(result["phase_bank_m3"]), result["final_bank_m3"])

    def test_direct_and_staged_order_is_conditional(self):
        r = scenarios(252.62046875, 242.98990625)["scenarios"]
        self.assertLess(r["access_favors_temporary_rib"]["delta_m3_m"][0], 0)
        self.assertGreater(r["early_detour"]["delta_m3_m"][0], 0)
        self.assertLess(r["shorter_but_steeper"]["loaded_index_delta"]["20"], 0)
        self.assertGreater(r["shorter_but_steeper"]["loaded_index_delta"]["50"], 0)

    def test_empty_corpus(self):
        with self.assertRaises(ValueError):
            stl_measure("solid empty\nendsolid empty\n")

    def test_bad_stage_volumes(self):
        for final, interim in [(12, 12), (12, 16), (12, -2), (12, math.nan)]:
            with self.subTest(final=final, interim=interim), self.assertRaises(ValueError):
                scenarios(final, interim)

    def test_loose_conversion_does_not_determine_fill_supply(self):
        common = 10, .85, .90, (7, 2)
        a, b = (soil(common[0], swell, *common[1:]) for swell in (1.1, 1.5))
        self.assertNotEqual(a["loose_m3"],b["loose_m3"])
        self.assertEqual(a["usable_compacted_m3"],b["usable_compacted_m3"])

    def test_receiver_account_closes(self):
        for bank in (120, 260, 400):
            r = soil(bank,1.2,.85,.9,(140,45,12))
            self.assertAlmostEqual(r["surplus_compacted_m3"]-r["shortfall_compacted_m3"],
                                   r["usable_compacted_m3"]-r["compacted_target_m3"])
            self.assertEqual(min(r["surplus_compacted_m3"],r["shortfall_compacted_m3"]),0)

    def test_conversions_fail_closed(self):
        for args in ((5,.8,1,.9,(1,)),(5,1.2,1.3,.9,(1,)),(5,1.2,1,.9,(-1,)),
                     (5,1.2,.9,0,(1,)),(5,1.2,1,math.inf,(1,))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                soil(*args)

    def test_start_plane_variants(self):
        v = sensitivity({"A":260,"B":252.62046875,"C":244.55559375})
        rows = v["scenarios"]
        self.assertAlmostEqual(rows["-0.2"]["A"]["reference"]["bank_m3"],228.6)
        self.assertAlmostEqual(rows["0.2"]["A"]["reference"]["bank_m3"],292)
        self.assertGreater(rows["0.2"]["B"]["reference"]["surplus_compacted_m3"],0)
        self.assertGreater(rows["-0.2"]["B"]["reference"]["shortfall_compacted_m3"],0)


if __name__ == "__main__":
    unittest.main()

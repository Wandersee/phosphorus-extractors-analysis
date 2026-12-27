import csv
import unittest

from demo import SAMPLE, summarize


class SyntheticDemo(unittest.TestCase):
    def setUp(self):
        with SAMPLE.open(encoding="utf-8", newline="") as stream:
            self.rows = list(csv.DictReader(stream))

    def test_summary(self):
        stats = summarize(self.rows)
        self.assertEqual(len(stats), 144)
        self.assertTrue(all(r[4] == 4 for r in stats))
        self.assertEqual(max(r[2] for r in stats if r[0] == "V"), 770)
        self.assertEqual(max(r[2] for r in stats if r[0] != "V"), 370)
        self.assertAlmostEqual(stats[0][5], 23.38)
        self.assertAlmostEqual(stats[0][6], 28.51547913)

    def test_order(self):
        self.assertEqual(summarize(self.rows), summarize(reversed(self.rows)))

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            summarize(self.rows[:-1])

    def test_invalid(self):
        for key, value in [("P_Olsen_mg_dm3", "nan"), ("P_resin_mg_dm3", "inf"),
                           ("replicate", "2"), ("p_dose_mg_dm3", "37"),
                           ("sample_code", self.rows[1]["sample_code"])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize([dict(self.rows[0], **{key: value}), *self.rows[1:]])

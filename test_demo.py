import csv
import math
from collections import defaultdict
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
        by_key = {row[:4]: row[5:] for row in stats}
        for soil, avg, sd in [("LVA", 23.38, 28.51547913), ("RY", 37.56875, 16.42237330)]:
            actual = by_key[soil, 0, 0, "Mehlich-1"]
            self.assertAlmostEqual(actual[0], avg)
            self.assertAlmostEqual(actual[1], sd)

    def test_all_groups(self):
        expected = defaultdict(list)
        for row in self.rows:
            key = (row["soil_label"], int(row["p_level_percent"]), float(row["p_dose_mg_dm3"]))
            for method, field in [("Mehlich-1", "P_Mehlich1_mg_dm3"),
                                  ("Mehlich-3", "P_Mehlich3_mg_dm3"),
                                  ("Resin", "P_resin_mg_dm3"), ("Olsen", "P_Olsen_mg_dm3")]:
                expected[key + (method,)].append(float(row[field]))
        for *key, n, avg, sd in summarize(self.rows):
            values = expected.pop(tuple(key))
            self.assertEqual(n, len(values))
            center = sum(values) / len(values)
            self.assertAlmostEqual(avg, center)
            self.assertAlmostEqual(sd, math.sqrt(sum((x - center)**2 for x in values) / (n - 1)))
        self.assertFalse(expected)

    def test_swapped_unique_ids(self):
        a, b = self.rows[:2]
        a["sample_code"], b["sample_code"] = b["sample_code"], a["sample_code"]
        with self.assertRaisesRegex(ValueError, "sample_code"):
            summarize(self.rows)

    def test_missing_column(self):
        for row in self.rows:
            del row["P_resin_mg_dm3"]
        with self.assertRaisesRegex(ValueError, "P_resin"):
            summarize(self.rows)

    def test_order(self):
        self.assertEqual(summarize(self.rows), summarize(reversed(self.rows)))

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            summarize(self.rows[:-1])

    def test_invalid(self):
        for key, value in [("P_Olsen_mg_dm3", "nan"), ("P_resin_mg_dm3", "inf"),
                           ("P_Mehlich1_mg_dm3", "-1"), ("replicate", "2"), ("p_dose_mg_dm3", "37"),
                           ("sample_code", self.rows[1]["sample_code"])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize([dict(self.rows[0], **{key: value}), *self.rows[1:]])

import json
import unittest
from unittest.mock import patch

import kit
import summarize


class SummaryTests(unittest.TestCase):
    def test_private_fields_never_echoed(self):
        raw = ("2026-12-20 ath11k QMI " + kit.VERSIONS["A"] +
               " MAC ab:cd:ef:12:34:56 SSID SecretNetwork 10.7.8.9 "
               "device ID serial123\nMHI SBL\nRDDM ExIPC").encode()
        r = summarize.summarize(raw)
        s = json.dumps(r)
        self.assertEqual(r["expected_identity_line_counts"], {"A": 1, "B": 0})
        self.assertEqual(r["marker_line_counts"]["RDDM"], 1)
        for private in ("ab:cd:ef:12:34:56", "SecretNetwork", "10.7.8.9", "serial123",
                        "2026-12-20", kit.VERSIONS["A"]):
            self.assertNotIn(private, s)
        self.assertFalse(r["phase_or_cause_proven"])

    def test_marker_is_not_confirmed_failure(self):
        r = summarize.summarize(b"No RDDM observed\nSBL was not entered")
        self.assertEqual(r["marker_line_counts"]["RDDM"], 1)
        self.assertFalse(r["phase_or_cause_proven"])

    def test_identity_partial_not_counted(self):
        r = summarize.summarize((kit.VERSIONS["B"] + "-modified").encode())
        self.assertEqual(r["expected_identity_line_counts"]["B"], 0)

    def test_limit(self):
        with patch.object(summarize, "LIMIT", 10):
            with self.assertRaises(ValueError):
                summarize.summarize(b"x" * 11)

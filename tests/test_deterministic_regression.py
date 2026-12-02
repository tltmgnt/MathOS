"""Visible mathematical regression, not an independent evaluation."""
import unittest
from unittest.mock import patch
from mathos.research import domain_router
from mathos.research.deterministic_regression import cases,report

SHA="a"*40


class DeterministicRegressionTests(unittest.TestCase):
    def test_fixed_catalog_and_exact_replay(self):
        rows=cases()
        self.assertEqual(len(rows),24)
        self.assertEqual(len({r["id"] for r in rows}),len(rows))
        self.assertEqual(len({domain_router.obligation_id(r["obligation"])
                              for r in rows}),len(rows))
        self.assertEqual({r["obligation"]["operation"] for r in rows},
                         set(domain_router.catalog()))
        result=report(source_sha=SHA)
        self.assertEqual(result["matched"],result["total"],result)
        self.assertEqual(len(result["domains"]),7)
        self.assertFalse(result["independent_held_out"])
        self.assertFalse(result["kernel_verified"])
        self.assertEqual(result,report(source_sha=SHA))

    def test_mismatch_retained(self):
        original=domain_router.verify
        def modified(body,candidate):
            checked=original(body,candidate)
            if checked is not None and body["operation"]=="prime.count":
                return {**checked,"observation":-1}
            return checked
        with patch("mathos.research.domain_router.verify",side_effect=modified):
            result=report(source_sha=SHA)
        failures=[r for r in result["cases"] if r["outcome"]!="matched"]
        self.assertEqual([r["id"] for r in failures],["R02","R03"])
        self.assertEqual(result["matched"],result["total"]-2)


if __name__=="__main__":
    unittest.main()

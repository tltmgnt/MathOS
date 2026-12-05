import copy
import os
import subprocess
import unittest
from unittest.mock import patch

from remetheon.research import atga_advisory as adv
from remetheon.research import atga_execute as ex


def chat(action):
    return {"choices": [{"finish_reason": "stop", "message": {
        "role": "assistant", "content": '{"action":"' + action + '"}'}}]}


def submit(ctx, response):
    return {"context_sha256": ex.fingerprint(ctx), "response": response}


class AdvisoryTests(unittest.TestCase):
    def test_distinct_profiles_and_model_validation(self):
        for profiles in (["xai", "xai"], ["unknown", "local"], ["local"]):
            with self.assertRaises(ValueError):
                adv.provider_list(profiles)
        self.assertTrue(adv.model_allowed("local", "fixture:latest"))
        self.assertFalse(adv.model_allowed("xai", "../secret"))
        self.assertFalse(adv.model_allowed("huggingface", "org/model:unapproved"))

    def test_blocked_and_invalid_context(self):
        with patch.object(adv.planner, "plan", return_value={"digest": "a" * 64,
                "body": {"tasks": [{"gate": "notation", "status": "blocked"}]}}):
            with self.assertRaises(ValueError):
                adv.context("fixture", "unified", "notation", "review-manually")
        with self.assertRaises(ValueError):
            adv.context("fixture", "unified", "workspace", "arbitrary raw log")

    def test_live_requires_exact_approval_and_consent_before_any_call(self):
        ctx = {"target": "unified", "gate": "workspace", "category": "review-manually"}
        models = {"xai": "fixture", "local": "fixture"}
        approved = ex.fingerprint({"context": ctx, "models": models})
        with patch.object(adv, "context", return_value=ctx), patch.object(adv, "invoke") as invoke:
            with self.assertRaises(ValueError):
                adv.live("fixture", ctx, models, "0" * 64, allow_live=True, allow_local=True)
            with patch.dict(os.environ, {"XAI_API_KEY": "fixture"}, clear=True):
                with self.assertRaises(ValueError):
                    adv.live("fixture", ctx, models, approved, allow_live=True)
            invoke.assert_not_called()

    def test_live_normalized_votes_and_failure_are_advisory(self):
        ctx = {"target": "unified", "gate": "workspace", "category": "review-manually"}
        models = {"xai": "fixture", "local": "fixture"}
        approved = ex.fingerprint({"context": ctx, "models": models})
        seen = []
        def invoke(mods, script, args, *, credential=None):
            seen.append((args[0], credential))
            if args[0] == "local":
                raise subprocess.TimeoutExpired("fixture", 1)
            body = {"provider": args[0], "model": args[1], "diagnostic_category": args[2],
                    "suggestion": "review-manually", "status": "advisory-review-required",
                    "execution_authorized": False}
            return {"report": body, "sha256": ex.fingerprint(body)}
        with patch.object(adv, "context", return_value=ctx), patch.object(adv, "modules", return_value={}), \
             patch.object(adv, "invoke", side_effect=invoke), \
             patch.dict(os.environ, {"XAI_API_KEY": "fixture-secret", "OPENAI_API_KEY": "unrelated"}, clear=True):
            result = adv.live("fixture", ctx, models, approved, allow_live=True, allow_local=True)
        self.assertEqual(seen, [("local", None), ("xai", ("XAI_API_KEY", "fixture-secret"))])
        self.assertEqual(result["body"]["status"], "incomplete-review-required")
        self.assertFalse(result["body"]["execution_authorized"])
        self.assertNotIn("fixture-secret", str(result))


@unittest.skipUnless(os.environ.get("ATGA_TRU_CHECKOUT"), "pinned TopoRepair checkout required")
class PinnedAdvisoryTests(unittest.TestCase):
    def setUp(self):
        self.checkout = os.environ["ATGA_TRU_CHECKOUT"]
        self.ctx = adv.context(self.checkout, "unified", "workspace", "review-security")

    def test_actual_consensus_and_exact_replay(self):
        providers = ["local", "xai"]
        submissions = {"local": submit(self.ctx, {"action": "review-security"}),
                       "xai": submit(self.ctx, chat("review-security"))}
        packet = adv.offline(self.checkout, self.ctx, providers, submissions)
        self.assertEqual(packet["body"]["status"], "aligned-review-required")
        self.assertEqual(packet["body"]["consensus"], "review-security")
        self.assertTrue(adv.verify(self.checkout, self.ctx, providers, submissions, packet))
        self.assertEqual(packet["body"]["verified_gate_count"], 0)
        forged = copy.deepcopy(packet)
        forged["body"]["execution_authorized"] = True
        forged["digest"] = ex.fingerprint(forged["body"])
        self.assertFalse(adv.verify(self.checkout, self.ctx, providers, submissions, forged))

    def test_disagreement_missing_and_wrong_context(self):
        providers = ["local", "xai", "meta"]
        submissions = {"local": submit(self.ctx, {"action": "review-security"}),
                       "xai": submit(self.ctx, chat("review-manually")),
                       "meta": submit(self.ctx, chat("review-manually"))}
        result = adv.offline(self.checkout, self.ctx, providers, submissions)["body"]
        self.assertEqual(result["status"], "disagreement-review-required")
        self.assertIsNone(result["consensus"])
        del submissions["meta"]
        submissions["xai"]["context_sha256"] = "0" * 64
        result = adv.offline(self.checkout, self.ctx, providers, submissions)["body"]
        self.assertEqual(result["votes"]["meta"]["status"], "missing")
        self.assertEqual(result["votes"]["xai"]["status"], "rejected")
        self.assertEqual(result["status"], "incomplete-review-required")
        stale = dict(self.ctx, planning_digest="0" * 64)
        with self.assertRaises(ValueError):
            adv.offline(self.checkout, stale, providers, submissions)


if __name__ == "__main__":
    unittest.main()

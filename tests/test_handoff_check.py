import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import handoff_check as hc

FIXTURE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures", "clinic_workflow.json")


def base_spec():
    return hc.load_spec(FIXTURE)


class TestValidateWorkflow(unittest.TestCase):
    def test_fixture_is_clean(self):
        self.assertEqual(hc.validate_workflow(base_spec()), [])

    def test_missing_intents_list(self):
        self.assertEqual(len(hc.validate_workflow({})), 1)

    def test_missing_field_flagged(self):
        spec = {"intents": [{"name": "x", "response": "a long enough response"}]}
        problems = hc.validate_workflow(spec)
        self.assertTrue(any("utterances" in p for p in problems))

    def test_duplicate_names_flagged(self):
        spec = base_spec()
        spec["intents"].append(dict(spec["intents"][0]))
        problems = hc.validate_workflow(spec)
        self.assertTrue(any("duplicate" in p for p in problems))

    def test_thin_utterances_flagged(self):
        spec = {"intents": [{"name": "x", "utterances": ["only one"], "response": "a long enough response"}]}
        self.assertTrue(any("fewer than 3" in p for p in hc.validate_workflow(spec)))


class TestMalformedSpecs(unittest.TestCase):
    def with_field(self, field, value):
        spec = base_spec()
        spec[field] = value
        return spec

    def test_non_object_spec_flagged(self):
        self.assertEqual(hc.validate_workflow([1]), ["spec must be an object"])
        self.assertLessEqual(hc.readiness_score([1]), 40.0)

    def test_non_object_intent_flagged(self):
        spec = self.with_field("intents", ["oops"] + base_spec()["intents"])
        self.assertIn("intent 0: must be an object", hc.validate_workflow(spec))
        self.assertGreaterEqual(hc.readiness_score(spec), 0.0)

    def test_non_string_intent_name_flagged(self):
        spec = base_spec()
        spec["intents"][0]["name"] = ["booking"]
        self.assertTrue(any("name must be a string" in p for p in hc.validate_workflow(spec)))
        hc.language_coverage(spec)

    def test_bad_escalation_does_not_crash(self):
        coverage = hc.handoff_coverage(self.with_field("escalation", ["medical"]))
        self.assertEqual(coverage["covered"], [])

    def test_bad_faq_entries_flagged_and_skipped(self):
        spec = self.with_field("faqs", ["question", {"question": None, "answer": "x"}])
        problems = hc.validate_workflow(spec)
        self.assertEqual(len([p for p in problems if p.startswith("faq ")]), 2)
        self.assertEqual(hc.faq_gap_report(spec), [])

    def test_faqs_must_be_list(self):
        spec = self.with_field("faqs", {"question": "q"})
        self.assertIn("faqs must be a list", hc.validate_workflow(spec))

    def test_bad_localized_responses_do_not_crash(self):
        report = hc.language_coverage(self.with_field("localized_responses", ["en"]))
        self.assertEqual(report["en"]["localized"], 0)
        report = hc.language_coverage(self.with_field("localized_responses", {"en": ["a"]}))
        self.assertEqual(report["en"]["localized"], 0)


class TestHandoffCoverage(unittest.TestCase):
    def test_counts_covered_reasons(self):
        cov = hc.handoff_coverage(base_spec())
        self.assertEqual(len(cov["covered"]), 4)
        self.assertEqual(cov["missing"], ["payment"])

    def test_coverage_ratio(self):
        self.assertAlmostEqual(hc.handoff_coverage(base_spec())["coverage"], 0.8)

    def test_empty_escalation_zero(self):
        self.assertEqual(hc.handoff_coverage({"escalation": {}})["coverage"], 0.0)


class TestFaqGaps(unittest.TestCase):
    def test_flags_answer_without_topic(self):
        gaps = hc.faq_gap_report(base_spec())
        self.assertEqual(gaps, ["How much is a consultation?"])

    def test_clean_faq_no_gap(self):
        spec = {"faqs": [{"question": "Do you offer vaccines?", "answer": "Yes, vaccines are available daily."}]}
        self.assertEqual(hc.faq_gap_report(spec), [])


class TestLanguageCoverage(unittest.TestCase):
    def test_fixture_shares(self):
        langs = hc.language_coverage(base_spec())
        self.assertEqual(langs["hi"]["share"], 1.0)
        self.assertEqual(langs["te"]["share"], 0.5)

    def test_empty_localization(self):
        self.assertEqual(hc.language_coverage({"intents": [{"name": "a"}]})["hi"]["share"], 0.0)


class TestReadinessScore(unittest.TestCase):
    def test_fixture_score_band(self):
        score = hc.readiness_score(base_spec())
        self.assertGreaterEqual(score, 60)
        self.assertLess(score, 90)

    def test_perfect_spec_scores_high(self):
        spec = base_spec()
        spec["escalation"]["payment"] = "transfer to billing desk"
        spec["faqs"] = []
        spec["localized_responses"]["te"] = spec["localized_responses"]["hi"]
        spec["localized_responses"]["en"] = spec["localized_responses"]["hi"]
        self.assertEqual(hc.readiness_score(spec), 100.0)

    def test_empty_spec_scores_low(self):
        self.assertLessEqual(hc.readiness_score({}), 40)

    def test_score_never_negative(self):
        self.assertGreaterEqual(hc.readiness_score({"intents": [{"name": "x"}]}), 0.0)


if __name__ == "__main__":
    unittest.main()

"""Deterministic checker for AI-employee conversation workflows.

Built for Scandum's full-stack intern application: validates a workflow spec
(intents, slots, escalation rules, FAQ coverage) before an AI employee goes
in front of real customers. Standard library only; no model calls.
"""

import json

REQUIRED_INTENT_FIELDS = ("name", "utterances", "response")
HANDOFF_REASONS = ("user_request", "low_confidence", "medical", "payment", "complaint")


def load_spec(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _intent_dicts(spec):
    intents = _mapping(spec).get("intents")
    return [intent for intent in intents if isinstance(intent, dict)] if isinstance(intents, list) else []


def validate_workflow(spec):
    """Return human-readable problems with a workflow spec; empty means clean."""
    if not isinstance(spec, dict):
        return ["spec must be an object"]
    problems = []
    intents = spec.get("intents")
    if not isinstance(intents, list) or not intents:
        return ["spec must define a non-empty intents list"]

    names = set()
    for i, intent in enumerate(intents):
        where = "intent %d" % i
        if not isinstance(intent, dict):
            problems.append("%s: must be an object" % where)
            continue
        for field in REQUIRED_INTENT_FIELDS:
            if field not in intent:
                problems.append("%s: missing %s" % (where, field))
        name = intent.get("name")
        if "name" in intent and not isinstance(name, str):
            problems.append("%s: name must be a string" % where)
        elif name in names:
            problems.append("%s: duplicate intent name %r" % (where, name))
        elif isinstance(name, str):
            names.add(name)
        utt = intent.get("utterances")
        if isinstance(utt, list) and len(utt) < 3:
            problems.append("%s (%s): fewer than 3 sample utterances" % (where, name))
        resp = intent.get("response")
        if isinstance(resp, str) and len(resp.strip()) < 10:
            problems.append("%s (%s): response too short to be useful" % (where, name))
    faqs = spec.get("faqs", [])
    if not isinstance(faqs, list):
        problems.append("faqs must be a list")
    else:
        for i, faq in enumerate(faqs):
            if not isinstance(faq, dict) or not isinstance(faq.get("question"), str) or not isinstance(faq.get("answer"), str):
                problems.append("faq %d: must be an object with string question and answer" % i)
    return problems


def handoff_coverage(spec):
    """Which HANDOFF_REASONS have an explicit escalation rule."""
    rules = _mapping(_mapping(spec).get("escalation"))
    covered = [r for r in HANDOFF_REASONS if rules.get(r)]
    missing = [r for r in HANDOFF_REASONS if not rules.get(r)]
    return {"covered": covered, "missing": missing, "coverage": round(len(covered) / len(HANDOFF_REASONS), 4)}


def faq_gap_report(spec):
    """FAQ entries whose answer does not mention the topic keywords."""
    gaps = []
    faqs = _mapping(spec).get("faqs")
    for faq in faqs if isinstance(faqs, list) else []:
        if not isinstance(faq, dict) or not isinstance(faq.get("question"), str) or not isinstance(faq.get("answer"), str):
            continue
        q = faq["question"].lower()
        a = faq["answer"].lower()
        keywords = [w.strip("?.!,;:()") for w in q.split() if len(w.strip("?.!,;:()")) > 4]
        if keywords and not any(k in a for k in keywords):
            gaps.append(faq.get("question"))
    return gaps


def language_coverage(spec, required=("en", "hi", "te")):
    """Per-language share of intents that have localized responses."""
    localized = _mapping(_mapping(spec).get("localized_responses"))
    intents = _intent_dicts(spec)
    report = {}
    for lang in required:
        translated = _mapping(localized.get(lang))
        done = sum(1 for it in intents if isinstance(it.get("name"), str) and it["name"] in translated)
        report[lang] = {"localized": done, "total": len(intents), "share": round(done / len(intents), 4) if intents else 0.0}
    return report


def readiness_score(spec):
    """0-100 readiness: validation, handoff coverage, FAQ and localization."""
    problems = validate_workflow(spec)
    handoff = handoff_coverage(spec)
    faq_gaps = faq_gap_report(spec)
    langs = language_coverage(spec)
    score = 100.0
    score -= 15 * min(len(problems), 3)
    score -= 25 * (1 - handoff["coverage"])
    score -= 5 * min(len(faq_gaps), 4)
    shares = [v["share"] for v in langs.values()]
    score -= 20 * (1 - (sum(shares) / len(shares) if shares else 0))
    return max(round(score, 1), 0.0)

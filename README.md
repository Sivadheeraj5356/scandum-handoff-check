# scandum-handoff-check

Deterministic pre-launch checker for AI-employee conversation workflows,
built as a working demo for Scandum's full-stack intern opening (voice-first,
multilingual AI employees for Indian businesses).

Given a workflow spec (intents, sample utterances, responses, escalation
rules, FAQs, localized responses), it checks what a customer will hit before
the AI employee goes live:

1. **Spec validation** (`validate_workflow`) - missing fields, duplicate
   intent names, intents with too few sample utterances, stub responses.
2. **Handoff coverage** (`handoff_coverage`) - which escalation reasons
   (user request, low confidence, medical, payment, complaint) actually
   have a rule, so a bot never strands a customer.
3. **FAQ gap report** (`faq_gap_report`) - FAQ answers that never address
   the question's topic keywords.
4. **Language coverage** (`language_coverage`) - per-language share of
   intents with localized responses (default en/hi/te).
5. **Readiness score** (`readiness_score`) - one 0-100 number combining all
   of the above for a launch gate.

## Run

```bash
python -m unittest discover -s tests -v   # 16 tests
```

Fixture: `fixtures/clinic_workflow.json` - a synthetic clinic reception
workflow (English/Hindi/Telugu), the kind of customer-facing deployment
Scandum's AI employees handle. No dependencies beyond the Python 3
standard library. Built by Siva Dheeraj (github.com/Sivadheeraj5356) as
company-specific proof of work; fixture data is synthetic.

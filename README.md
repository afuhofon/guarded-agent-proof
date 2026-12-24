# Guarded Customer-Message Agent Proof

**Honest demo label:** This is a proof-of-work demonstration built with fake sample messages. It is not client work, it uses no real AI API, it holds no secrets or client data, and it never sends a real message.

## What it proves

- Classifies customer messages into: booking, price, refund, complaint, medical, legal, personal-data, and general.
- Checks the most sensitive categories first, so a medical message that also mentions booking is still treated as medical.
- Drafts safe replies that never invent prices, policies, promises, or results.
- Escalates refund, complaint, medical, legal, and personal-data messages to a human with a clear reason.
- Requires human approval for every draft; simulated sending refuses unapproved drafts.
- Logs every decision as JSON lines: category, confidence, matched terms, escalation, and draft status.

## Guardrails

1. The agent must not diagnose or give medical advice; medical cases go to a qualified human.
2. The agent must not give legal advice.
3. The agent must not promise a refund or quote an invented price.
4. The agent must not collect passwords or card details; personal-data requests use a verified human process.
5. A human approves sensitive messages, prices, and final decisions.

## Architecture

```text
Customer message
  -> classify (sensitive categories first)
  -> escalate?  yes -> human queue with reason + safe draft
                no  -> safe draft
  -> human approval (pending_approval -> approved)
  -> simulated send only (refuses unapproved drafts)
  -> JSON-lines decision log
```

## Run it

```bash
cd ~/workspace/guarded-agent-proof
python3 guarded_agent.py sample-messages.json --log logs/events.log
```

## Test it

```bash
python3 -m unittest discover -s tests -v
```

## Production replacement points

- Replace rule-based classification with a tested AI model plus the same guardrails, or keep rules for sensitive categories.
- Connect client-owned WhatsApp/email/CRM accounts; never store credentials in code.
- Add consent and opt-out handling, privacy review, retries, rate limits, and audit retention.
- Keep human approval for refunds, complaints, medical, legal, personal-data, and price messages.
- Measure accuracy on real, consented, anonymised examples before trusting automation.

## Limitations

Demo only with fake data; rule-based keyword matching can miss unusual wording; no real AI API, no real sending, no database, no authentication, and no CRM integration. Production use needs client-owned accounts, privacy review, and human approval kept in place.

## Related proof

- Clinic API proof, n8n clinic proof, lead follow-up proof, and CRM pipeline proof in the same GitHub portfolio.

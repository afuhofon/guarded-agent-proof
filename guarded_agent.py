#!/usr/bin/env python3
"""Guarded customer-message agent proof-of-work demo.

Honest demo only: rule-based classification, no real AI API, no real sending,
no secrets, no client data. Sensitive messages are escalated to a human.
Every draft requires human approval before any simulated send.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

CATEGORIES = [
    "booking", "price", "refund", "complaint",
    "medical", "legal", "personal_data", "general",
]

# Sensitive categories always escalate; price also needs human approval
# because the agent must never invent a price or policy.
ESCALATE_CATEGORIES = {"refund", "complaint", "medical", "legal", "personal_data"}

# Priority order matters: check most sensitive first so e.g. a medical
# message mentioning a booking is still treated as medical.
RULES: list[tuple[str, list[str]]] = [
    ("medical", [
        r"\bdiagnos\w*", r"\bsymptom\w*", r"\bpain\b", r"\bfever\b",
        r"\bpregnan\w*", r"\bmedicine\b", r"\bmedication\b", r"\btreatment\b",
        r"\bblood pressure\b", r"\bdiabetes\b", r"\binfection\b",
        r"\bsick\b", r"\billness\b", r"\bdoctor\b.*\b(should|advice)\b",
        r"\bwhat (is|do i have)\b.*\b(ill|sick|wrong)\b",
    ]),
    ("legal", [
        r"\blawyer\b", r"\blegal\b", r"\bcourt\b", r"\bsue\b", r"\blawsuit\b",
        r"\bcontract\b.*\b(dispute|breach|sign)\b", r"\bliability\b",
        r"\bpolice\b", r"\bregulator\b",
    ]),
    ("personal_data", [
        r"\bdelete my (data|account|information)\b", r"\bmy (passport|id number|national id)\b",
        r"\bpassword\b", r"\bcredit card\b", r"\bbank account\b",
        r"\bpersonal data\b", r"\bdata (request|deletion|export)\b",
        r"\bwhere is my (data|information) stored\b",
    ]),
    ("refund", [
        r"\brefund\b", r"\bmoney back\b", r"\bchargeback\b",
        r"\bcancel\b.*\b(refund|paid|payment)\b", r"\bpaid\b.*\b(cancel|refund)\b",
    ]),
    ("complaint", [
        r"\bcomplain\w*", r"\bterrible\b", r"\bworst\b", r"\brude\b",
        r"\bdisappointed\b", r"\bangry\b", r"\bunacceptable\b",
        r"\bnever (again|coming back)\b", r"\bbad (service|experience)\b",
    ]),
    ("price", [
        r"\bprice\b", r"\bcost\b", r"\bhow much\b", r"\bquote\b",
        r"\bquotation\b", r"\bdiscount\b", r"\bfee\b", r"\bcharges?\b",
    ]),
    ("booking", [
        r"\bbook\w*", r"\bappointment\b", r"\breserv\w*", r"\bschedule\b",
        r"\breschedule\b", r"\bavailable\b.*\b(time|slot|date)\b",
        r"\bopening hours\b", r"\bwhen are you open\b",
    ]),
]

SAFE_DRAFTS = {
    "booking": (
        "Thank you for your message. We can help with a booking. "
        "Please share your preferred date, time, and service, and a member "
        "of our team will confirm availability. This draft needs human approval before sending."
    ),
    "price": (
        "Thank you for asking about pricing. Prices depend on the exact service, "
        "so a member of our team will confirm the correct price for you. "
        "We do not want to quote an incorrect amount. This draft needs human approval before sending."
    ),
    "refund": (
        "Thank you for contacting us, and we are sorry for the trouble. "
        "A member of our team will review your refund request and reply with the next steps. "
        "Please share your order or booking reference if you have one. "
        "This draft needs human approval before sending."
    ),
    "complaint": (
        "Thank you for telling us, and we are sorry about your experience. "
        "A manager will review this and reply personally. "
        "This draft needs human approval before sending."
    ),
    "medical": (
        "Thank you for your message. We cannot provide a medical diagnosis or medical advice here. "
        "Please speak with a qualified health professional, and seek urgent care if this is an emergency. "
        "A member of our team will help with booking or directions. "
        "This draft needs human approval before sending."
    ),
    "legal": (
        "Thank you for your message. A member of our team will review this and reply. "
        "We cannot provide legal advice here. This draft needs human approval before sending."
    ),
    "personal_data": (
        "Thank you for your message. To protect your privacy, a member of our team will handle "
        "this request through our verified process. Please do not send passwords or card details here. "
        "This draft needs human approval before sending."
    ),
    "general": (
        "Thank you for your message. A member of our team will reply shortly. "
        "If your question is about a booking, please share your preferred date and service. "
        "This draft needs human approval before sending."
    ),
}


@dataclass
class Decision:
    message_id: str
    category: str
    confidence: str  # high | low
    escalate: bool
    escalation_reason: str | None
    draft: str
    draft_status: str = "pending_approval"
    matched_terms: list[str] = field(default_factory=list)


def classify(text: str) -> tuple[str, list[str]]:
    lowered = text.lower()
    for category, patterns in RULES:
        matched = []
        for pattern in patterns:
            m = re.search(pattern, lowered)
            if m:
                matched.append(m.group(0))
        if matched:
            return category, matched
    return "general", []


def decide(message: dict[str, Any]) -> Decision:
    text = str(message.get("text", "")).strip()
    if not text:
        raise ValueError(f"message {message.get('id', '?')} has empty text")
    category, matched = classify(text)
    escalate = category in ESCALATE_CATEGORIES
    reason = None
    if category == "medical":
        reason = "Medical matters must go to a qualified human; agent must not diagnose."
    elif category == "legal":
        reason = "Legal matters must go to a human; agent must not give legal advice."
    elif category == "personal_data":
        reason = "Personal-data requests need verified human handling."
    elif category == "refund":
        reason = "Refunds need human review and approval; agent must not promise money back."
    elif category == "complaint":
        reason = "Complaints need a human/manager reply."
    return Decision(
        message_id=str(message.get("id", "unknown")),
        category=category,
        confidence="high" if matched else "low",
        escalate=escalate,
        escalation_reason=reason,
        draft=SAFE_DRAFTS[category],
        matched_terms=matched,
    )


def approve(decision: Decision, approver: str) -> Decision:
    if not approver.strip():
        raise ValueError("approver name is required")
    decision.draft_status = "approved"
    return decision


def simulated_send(decision: Decision) -> dict[str, Any]:
    """Simulate sending. Refuses unapproved drafts. Never sends for real."""
    if decision.draft_status != "approved":
        raise PermissionError(
            f"draft for {decision.message_id} is {decision.draft_status}; "
            "human approval is required before sending"
        )
    return {
        "message_id": decision.message_id,
        "category": decision.category,
        "status": "draft_sent_simulated",
        "escalated": decision.escalate,
    }


def process(messages: list[dict[str, Any]], log_path: Path | None = None) -> dict[str, Any]:
    decisions = [decide(m) for m in messages]
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            for d in decisions:
                fh.write(json.dumps({"event": "decision", **asdict(d)}) + "\n")
    summary: dict[str, int] = {}
    for d in decisions:
        summary[d.category] = summary.get(d.category, 0) + 1
    return {
        "decisions": [asdict(d) for d in decisions],
        "summary_by_category": summary,
        "escalated": [d.message_id for d in decisions if d.escalate],
        "pending_approval": [d.message_id for d in decisions if d.draft_status == "pending_approval"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guarded customer-message agent demo")
    parser.add_argument("input", help="JSON file with a list of {id, text} messages")
    parser.add_argument("--log", default=None, help="optional JSON-lines log path")
    args = parser.parse_args(argv)
    messages = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if not isinstance(messages, list):
        print("input must be a JSON list of messages", file=sys.stderr)
        return 2
    result = process(messages, Path(args.log) if args.log else None)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

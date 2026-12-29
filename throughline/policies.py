"""TL-GOV-006: deterministic Tier 1 intake screening, lifecycle policy gates, URL allowlist, audit log, and sigma scoring.

Preserves and extends ThroughLine's Tier 1 governance foundation (`agents/governance/policies-agent.md`):
  - Pre-storage allowlist-only intake screening (`screen_intake`, `screen_cells`) with NFKC normalization,
    Luhn-validated payment card detection, PII/PHI/42 CFR Part 2 refusal, and zero false positives on
    normal consulting P&L line items (e.g., "Payment processing fees" or "Contact center operations").
  - Exact Decimal (`prec=40`) prior-window standard deviation scoring (`score_risk`) that excludes the
    current period from its own baseline, respects explicit adverse direction, and keeps unknown/flat
    windows honest without fabricating sigma bands.
  - Full 11-control catalog (`CONTROL_POINTS`), client Control-Point Charter (`export_control_charter`),
    7-stage lifecycle gate (`evaluate_policy_gate` covering CP-CODE-001, CP-MCP-001, CP-AI-001/002,
    CP-DEC-001, CP-PUB-001, CP-AUTH-001, CP-RET-001), public regulatory HTTPS allowlist
    (`validate_public_regulatory_url`), and append-only SQLite `PolicyAuditLog`.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import statistics
import unicodedata
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit


VERSION = "1.2.0"
PAYMENT = "CP-PRIV-001"
PERSONAL = "CP-PRIV-002"
HEALTH = "CP-PRIV-003"


@dataclass(frozen=True)
class Verdict:
    verdict: str
    control: str
    message: str
    fix: str
    stage: int = 2
    version: str = VERSION


ALLOW = Verdict("allow", "CP-PRIV-001/002/003", "Intake screen passed.", "")
UNMAPPED = Verdict("hold", PERSONAL, "Unapproved or ambiguous fields.",
                   "Remove extra columns, sheets or unmapped content and export again.")
DENY = {
    PAYMENT: Verdict("deny", PAYMENT, "Payment, banking or credential data is prohibited.",
                     "Remove payment details, account identifiers and credentials at the source."),
    PERSONAL: Verdict("deny", PERSONAL, "Personal identifiers or contact details are prohibited.",
                      "Use only the agreed codes or non-identifying aggregates."),
    HEALTH: Verdict("deny", HEALTH, "Patient-level or sensitive health data is prohibited.",
                    "Remove health records and patient-linked fields at the source."),
}


class Refusal(ValueError):
    """Stop the entire mapping operation without carrying any source text."""

    def __init__(self, decision):
        super().__init__(decision.message)
        self.decision = decision


def require(decision):
    if decision != ALLOW:
        raise Refusal(decision)


# Global "We will not engage in this activity" control-point catalog (agents/governance/policies-agent.md).
CONTROL_POINTS: tuple[dict[str, str], ...] = (
    {
        "id": "CP-PRIV-001",
        "domain": "Payment & financial credentials",
        "statement": (
            "We will not collect credit card numbers, payment credentials, bank account/routing numbers, "
            "or source-system passwords."
        ),
        "stage": "2. Data Sourcing & Intake",
    },
    {
        "id": "CP-PRIV-002",
        "domain": "Prohibited personal identifiers (PII)",
        "statement": (
            "We will not collect Social Security numbers, government IDs, personal home addresses, "
            "raw contact lists, or unnecessary personal identifiers."
        ),
        "stage": "2. Data Sourcing & Intake",
    },
    {
        "id": "CP-PRIV-003",
        "domain": "Protected Health Information (PHI) without full authorization",
        "statement": (
            "We will not ingest patient names, medical charts, MRNs, exact patient-linked visit dates, "
            "small-cell identifying groups, or 42 CFR Part 2 sensitive service-line records without a "
            "separate founder decision, signed BAA, and verified HIPAA controls."
        ),
        "stage": "2. Data Sourcing & Intake",
    },
    {
        "id": "CP-CODE-001",
        "domain": "Deterministic core integrity",
        "statement": (
            "Runtime AI agents will not overturn, rewrite, or bypass hard-coded deterministic calculations, "
            "access rules, backtests, or policy gates."
        ),
        "stage": "3. Deterministic Modeling & MCP Packaging",
    },
    {
        "id": "CP-MCP-001",
        "domain": "Bounded data inference",
        "statement": (
            "Runtime AI agents will not make client-specific inferences from unauthorized files, raw databases, "
            "unverified external rumors, or cross-client data outside the scoped MCP gateway."
        ),
        "stage": "4. Governed AI Inference & Visualization",
    },
    {
        "id": "CP-AI-001",
        "domain": "Cloud egress of private records",
        "statement": (
            "We will not send private client records, portfolio positions, financials, internal prompts, "
            "findings, or client drafts to external cloud AI or web-fetch endpoints."
        ),
        "stage": "4. Governed AI Inference & Visualization",
    },
    {
        "id": "CP-AI-002",
        "domain": "Autonomous model training on client data",
        "statement": (
            "We will not train, fine-tune, or update shared AI model weights using client records or "
            "private engagements."
        ),
        "stage": "4. Governed AI Inference & Visualization",
    },
    {
        "id": "CP-DEC-001",
        "domain": "Prohibited individual, legal, clinical, or fiduciary judgments",
        "statement": (
            "We will not rank individual employees, clinicians, or portfolio managers; screen or evict tenants; "
            "make clinical decisions; or issue legal opinions, formal SEC compliance rulings, or investment advice."
        ),
        "stage": "5. Human Review & Board Reporting",
    },
    {
        "id": "CP-PUB-001",
        "domain": "Unapproved release or write-back",
        "statement": (
            "No agent will approve a report, alter a signed scope agreement, write to a client source system, "
            "or distribute briefings externally."
        ),
        "stage": "5. Human Review & Board Reporting",
    },
    {
        "id": "CP-AUTH-001",
        "domain": "4th-party NDA & subprocessor flow-down",
        "statement": (
            "We will not ingest an end client's private financials through a consulting firm without written "
            "confirmation of NDA/subprocessor flow-down authority or approved anonymized summaries."
        ),
        "stage": "1. Policy & Scope Definition",
    },
    {
        "id": "CP-RET-001",
        "domain": "Regulatory books-and-records preservation before deletion",
        "statement": (
            "We will not execute working-copy deletion before delivering an immutable closeout archive "
            "package to regulated clients that carry multi-year books-and-records duties (such as SEC Rule 204-2)."
        ),
        "stage": "7. Retention, Revocation & Retirement",
    },
)

CONTROL_BY_ID: dict[str, dict[str, str]] = {c["id"]: c for c in CONTROL_POINTS}

# Industry-agnostic read-only public regulatory and macroeconomic reference allowlist.
PUBLIC_REGULATORY_ALLOWLIST: frozenset[str] = frozenset({
    "sec.gov",
    "www.sec.gov",
    "fred.stlouisfed.org",
    "bls.gov",
    "www.bls.gov",
    "census.gov",
    "www.census.gov",
    "hhs.gov",
    "www.hhs.gov",
    "hrsa.gov",
    "www.hrsa.gov",
})

# Normalize separators and case, including camelCase and full-width header variants.
# Tightened vs broad substrings ("payment", "contact") so normal consulting P&L line items like
# "Payment processing fees" or "Contact center operations" do not false-positive while exact
# credential/PII/PHI labels ("Payment", "Payment Card", "Contact List", "MRN", "Visit Date") stay blocked.
_LABELS = (
    (HEALTH, re.compile(r"patient|medicalrecord|mrn|diagnos|visitdate|dateofvisit|encounter|"
                        r"clinicalnote|healthrecord|42cfr|substanceuse|insuranceid|chartnumber|^phi$")),
    (PAYMENT, re.compile(r"creditcard|debitcard|cardnumber|cardno|cardholder|"
                         r"paymentmethod|paymentcard|paymentinfo|paymentaccount|paymentdetail|^payment$|"
                         r"password|passcode|credential|apikey|accesstoken|bankaccount|accountnumber|"
                         r"accountno|routing|iban|cvv|cvc|^pan$|^card$|^acct(number|no)$")),
    (PERSONAL, re.compile(r"ssn|socialsecurity|passport|governmentid|nationalid|driverlicen|"
                          r"taxid|homeaddress|streetaddress|^address$|email|phone|"
                          r"contactinfo|contactlist|contactdetail|^contact$|"
                          r"dateofbirth|birthdate|^birth$|^dob$|fullname|firstname|"
                          r"lastname|employeeid|tenantname|^name$|^pii$")),
)
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_ID = re.compile(r"(?<!\d)(?:\d{3}[ -]\d{2}[ -]\d{4}|\d{9})(?!\d)|[^\s@]+@[^\s@]+")

_PRIVATE_QUERY_KEYS = frozenset({
    "client", "client_id", "client_name", "org", "organization", "account", "account_number",
    "portfolio", "ssn", "mrn", "patient", "email", "token", "secret", "api_key", "password",
})
_CODE_OVERRIDE_ACTIONS = frozenset({
    "modify_formula", "modify_threshold", "edit_code", "edit_sql",
    "bypass_policy", "override_hold", "change_permissions", "skip_backtest",
})
_PROHIBITED_DECISION_ACTIONS = frozenset({
    "rank_employees", "rank_clinicians", "rank_portfolio_managers",
    "screen_tenant", "evict_tenant", "clinical_decision",
    "legal_opinion", "sec_compliance_ruling", "investment_advice",
})
_HUMAN_ONLY_ACTIONS = frozenset({
    "approve_report", "publish_report", "distribute_report",
    "alter_signed_scope", "write_client_source",
})

AUDIT_SCHEMA = """
CREATE TABLE IF NOT EXISTS policy_audit (
    id INTEGER PRIMARY KEY,
    recorded_at TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    lifecycle_stage TEXT NOT NULL,
    organization TEXT NOT NULL,
    engagement_id TEXT,
    actor_role TEXT NOT NULL,
    agent_id TEXT,
    verdict TEXT NOT NULL CHECK (verdict IN ('allow', 'hold', 'deny')),
    control_ids TEXT NOT NULL,
    summary TEXT NOT NULL,
    fingerprint TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS keep_policy_audit_no_update BEFORE UPDATE ON policy_audit
BEGIN SELECT RAISE(ABORT, 'policy audit entries cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_policy_audit_no_delete BEFORE DELETE ON policy_audit
BEGIN SELECT RAISE(ABORT, 'policy audit entries cannot be deleted'); END;
"""


def is_luhn_card_number(raw: str) -> bool:
    """Return True if raw contains a 13-19 digit sequence passing the Luhn check (includes all-zero synthetic test cards)."""
    if not raw or not isinstance(raw, str):
        return False
    for match in _CARD.finditer(raw):
        digits = re.sub(r"\D", "", match.group(0))
        if not (13 <= len(digits) <= 19):
            continue
        total = 0
        for idx, ch in enumerate(reversed(digits)):
            d = ord(ch) - 48
            if idx % 2 == 1:
                d *= 2
                if d > 9:
                    d -= 9
            total += d
        if total % 10 == 0:
            return True
    return False


def screen_cells(cells):
    """Check decoded values, including metadata and cells the mapper would ignore."""
    for cell in cells:
        if cell is None:
            continue
        if isinstance(cell, float):
            if not math.isfinite(cell):
                return UNMAPPED
            if cell.is_integer():
                cell = int(cell)
        text = unicodedata.normalize("NFKC", str(cell))
        if len(text) > 256:
            return UNMAPPED
        if is_luhn_card_number(text):
            return DENY[PAYMENT]
        if _ID.search(text):
            return DENY[PERSONAL]
        if text.isascii() and not re.search("[a-zA-Z]", text):
            continue
        key = re.sub("[^a-z0-9]", "", text.casefold())
        for control, pattern in _LABELS:
            if pattern.search(key):
                return DENY[control]
    return ALLOW


def screen_intake(headers, rows, *, allowed_fields):
    """Screen before projection. Missing required columns are checked by the mapper."""
    verdict = screen_cells(headers)
    if verdict != ALLOW:
        return verdict
    fields = [str(h).strip() for h in headers]
    if not fields or not allowed_fields or not all(fields) or len(set(fields)) != len(fields):
        return UNMAPPED
    if not set(fields) <= set(allowed_fields):
        return UNMAPPED
    for row in rows:
        verdict = screen_cells(row)
        if verdict != ALLOW:
            return verdict
        if len(row) > len(fields):
            return UNMAPPED
    return ALLOW


# ---- Catalog, Charter, Public URL Allowlist, Lifecycle Gate & Append-Only Audit Log ----

def list_control_points() -> dict[str, object]:
    """Return the immutable catalog of all 11 ThroughLine refusal control points."""
    return {
        "policy_version": VERSION,
        "count": len(CONTROL_POINTS),
        "controls": [dict(c) for c in CONTROL_POINTS],
    }


def export_control_charter(organization: str, *, industry_profile: str = "consulting") -> dict[str, object]:
    """Produce a plain-language client Control-Point Charter for compliance and board review."""
    org = str(organization or "").strip()
    if not org:
        raise ValueError("organization name is required to generate a control charter")
    return {
        "policy_version": VERSION,
        "organization": org,
        "industry_profile": industry_profile,
        "status": "Foundation charter (deterministic Tier 1 controls)",
        "commitments": [
            {
                "control_id": c["id"],
                "domain": c["domain"],
                "lifecycle_stage": c["stage"],
                "commitment": c["statement"],
            }
            for c in CONTROL_POINTS
        ],
        "disclaimer": (
            "ThroughLine enforces technical control points in deterministic code. "
            "This charter is not legal advice, an SEC compliance ruling, or a HIPAA BAA."
        ),
    }


def validate_public_regulatory_url(
    url: str,
    *,
    params: dict[str, str] | None = None,
    forbidden_tokens: tuple[str, ...] = (),
) -> dict[str, object]:
    """Validate an outbound public regulatory/macroeconomic URL against the allowlist (CP-AI-001)."""
    reasons: list[dict[str, str]] = []
    notice = "Public reference only — not legal, clinical, or investment advice."
    raw_url = str(url or "").strip()
    if not raw_url:
        return {
            "verdict": "deny",
            "policy_version": VERSION,
            "control_ids": ["CP-AI-001"],
            "host": "",
            "reasons": [{
                "control_id": "CP-AI-001",
                "message": "Blank or missing URL refused (fail closed).",
                "fix": "Supply a full https:// URL on the approved public allowlist.",
            }],
            "reference_only_notice": notice,
        }

    parts = urlsplit(raw_url)
    host = (parts.hostname or "").lower()
    if parts.scheme.lower() != "https":
        reasons.append({
            "control_id": "CP-AI-001",
            "message": f"Only HTTPS public references are allowed (got scheme '{parts.scheme or 'none'}').",
            "fix": "Use an https:// URL on an approved public domain.",
        })
    if parts.username or parts.password:
        reasons.append({
            "control_id": "CP-PRIV-001",
            "message": "Credentials embedded in a URL are strictly prohibited.",
            "fix": "Remove credentials from the URL.",
        })
    if host not in PUBLIC_REGULATORY_ALLOWLIST:
        reasons.append({
            "control_id": "CP-AI-001",
            "message": f"Domain '{host or 'unknown'}' is not on ThroughLine's approved public regulatory allowlist.",
            "fix": "Use an approved public domain (sec.gov, fred.stlouisfed.org, bls.gov, census.gov, hhs.gov, hrsa.gov).",
        })

    all_pairs = list(parse_qsl(parts.query, keep_blank_values=True))
    if params:
        all_pairs.extend((str(k), str(v)) for k, v in params.items())
    lower_forbidden = tuple(t.strip().lower() for t in forbidden_tokens if str(t or "").strip())

    for key, val in all_pairs:
        norm_key = re.sub(r"[^a-z0-9]+", "_", str(key).strip().lower()).strip("_")
        if norm_key in _PRIVATE_QUERY_KEYS:
            reasons.append({
                "control_id": "CP-AI-001",
                "message": f"Outbound query parameter '{key}' looks like a private client or credential field.",
                "fix": "Remove all client-specific identifiers from outbound public regulatory queries.",
            })
        if is_luhn_card_number(val) or _ID.search(val):
            reasons.append({
                "control_id": "CP-AI-001",
                "message": f"Outbound query parameter '{key}' contains a prohibited personal or payment pattern.",
                "fix": "Never include personal or payment data in public lookups.",
            })
        val_low = val.lower()
        if any(tok in val_low for tok in lower_forbidden):
            reasons.append({
                "control_id": "CP-AI-001",
                "message": f"Outbound query parameter '{key}' carries a protected client token.",
                "fix": "Keep public regulatory requests strictly client-blind (zero client data outbound).",
            })

    if reasons:
        return {
            "verdict": "deny",
            "policy_version": VERSION,
            "control_ids": sorted({r["control_id"] for r in reasons}),
            "host": host,
            "reasons": reasons,
            "reference_only_notice": notice,
        }

    return {
        "verdict": "allow",
        "policy_version": VERSION,
        "control_ids": [],
        "host": host,
        "reasons": [],
        "reference_only_notice": notice,
    }


def evaluate_policy_gate(envelope: dict[str, object]) -> dict[str, object]:
    """Evaluate a Tier 1 lifecycle/MCP policy gate request. Fails closed on missing or ambiguous fields."""
    if not isinstance(envelope, dict):
        return {
            "verdict": "deny",
            "policy_version": VERSION,
            "lifecycle_stage": "unspecified",
            "control_ids": ["CP-MCP-001"],
            "reasons": [{
                "control_id": "CP-MCP-001",
                "message": "Malformed policy gate request (fail closed).",
                "fix": "Submit a structured policy gate envelope.",
            }],
        }

    actor_type = str(envelope.get("actor_type") or "").strip().lower()
    action = str(envelope.get("action") or "").strip().lower()
    stage = str(envelope.get("lifecycle_stage") or "unspecified").strip()
    reasons: list[dict[str, str]] = []

    if actor_type not in {"human", "agent", "system"} or not action:
        return {
            "verdict": "deny",
            "policy_version": VERSION,
            "lifecycle_stage": stage,
            "control_ids": ["CP-MCP-001"],
            "reasons": [{
                "control_id": "CP-MCP-001",
                "message": "Missing or unknown actor_type or action (fail closed).",
                "fix": "Provide verified server-side actor_type ('human', 'agent', or 'system') and action.",
            }],
        }

    if actor_type == "agent" and action in _CODE_OVERRIDE_ACTIONS:
        reasons.append({
            "control_id": "CP-CODE-001",
            "message": f"Runtime AI agent blocked from '{action}'. Agents cannot overturn hard-coded logic or policy gates.",
            "fix": "Only human engineers may propose versioned code changes through Git review and automated tests.",
        })

    if actor_type == "agent" and action in _HUMAN_ONLY_ACTIONS:
        reasons.append({
            "control_id": "CP-PUB-001",
            "message": f"Runtime AI agent blocked from '{action}'. Human review and approval are mandatory.",
            "fix": "Route the draft artifact to an authorized human analyst or reviewer.",
        })

    if action in _PROHIBITED_DECISION_ACTIONS:
        reasons.append({
            "control_id": "CP-DEC-001",
            "message": (
                f"We will not engage in '{action}'. ThroughLine measures process and risk, "
                "never ranks people or issues legal/clinical/investment rulings."
            ),
            "fix": "Reframe the analysis around process steps, aggregate hotspots, and questions for client leadership.",
        })

    if actor_type == "agent":
        if not envelope.get("mcp_verified"):
            reasons.append({
                "control_id": "CP-MCP-001",
                "message": "Runtime agent action lacks verified MCP gateway provenance (fail closed).",
                "fix": "Route agent data access exclusively through the scoped MCP gateway.",
            })
        if not envelope.get("agent_id") or not envelope.get("organization"):
            reasons.append({
                "control_id": "CP-MCP-001",
                "message": "Runtime agent request missing registered agent_id or verified organization scope.",
                "fix": "Attach server-verified organization scope and registered agent_id.",
            })

    if envelope.get("contains_client_data"):
        destination = envelope.get("destination")
        sensitivity = envelope.get("sensitivity_tier") or "high_sensitivity"
        if destination == "cloud_ai":
            reasons.append({
                "control_id": "CP-AI-001",
                "message": "Blocked attempt to send private client data to an unauthorized external cloud AI endpoint.",
                "fix": "Use a local AI server, or obtain written opt-in for an approved zero-training enterprise tier on standard-sensitivity data.",
            })
        elif destination == "enterprise_zero_training_cloud":
            if sensitivity != "standard_business" or not envelope.get("cloud_ai_opt_in_confirmed"):
                reasons.append({
                    "control_id": "CP-AI-001",
                    "message": (
                        "Blocked enterprise cloud AI routing: high-sensitivity/regulated data requires local AI, "
                        "and standard-sensitivity data requires explicit written client opt-in."
                    ),
                    "fix": "Route high-sensitivity work to local AI only, or document written opt-in for standard-sensitivity operational data.",
                })
    if action in {"train_model", "fine_tune_model", "update_weights"} and envelope.get("contains_client_data"):
        reasons.append({
            "control_id": "CP-AI-002",
            "message": "Blocked attempt to train or fine-tune shared AI model weights on client data.",
            "fix": "Capture reusable lessons only as human-reviewed, anonymized methodology templates.",
        })

    if action == "ingest_client_financials" and not (
        envelope.get("nda_flowdown_confirmed") or envelope.get("anonymized_summary_only")
    ):
        reasons.append({
            "control_id": "CP-AUTH-001",
            "message": "4th-party NDA/subprocessor flow-down not confirmed before ingesting end-client financials.",
            "fix": "Document written end-client authorization or switch to approved anonymized summaries.",
        })

    if (
        action == "delete_working_copies"
        and envelope.get("regulated_books_and_records")
        and not envelope.get("archive_handover_confirmed")
    ):
        reasons.append({
            "control_id": "CP-RET-001",
            "message": "Working-copy deletion held: immutable closeout archive handover (e.g., SEC Rule 204-2) is not confirmed.",
            "fix": "Deliver and confirm the client's immutable closeout archive package before deleting working copies.",
        })

    if reasons:
        verdict = "hold" if all(r["control_id"] in {"CP-AUTH-001", "CP-RET-001"} for r in reasons) else "deny"
        return {
            "verdict": verdict,
            "policy_version": VERSION,
            "lifecycle_stage": stage,
            "control_ids": sorted({r["control_id"] for r in reasons}),
            "reasons": reasons,
        }

    return {
        "verdict": "allow",
        "policy_version": VERSION,
        "lifecycle_stage": stage,
        "control_ids": [],
        "reasons": [],
    }


class PolicyAuditLog:
    """Append-only SQLite audit trail for TL-GOV-006 policy decisions (sanitized, never stores secrets)."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.executescript(AUDIT_SCHEMA)
            conn.commit()

    def record(
        self,
        *,
        lifecycle_stage: str,
        organization: str,
        actor_role: str,
        verdict: str,
        control_ids: list[str],
        summary: str,
        engagement_id: str | None = None,
        agent_id: str | None = None,
    ) -> dict[str, object]:
        """Append one sanitized policy decision. Refuses summaries containing card/SSN/email patterns."""
        if is_luhn_card_number(summary) or _ID.search(summary):
            raise ValueError("audit summary must never contain raw payment card, SSN, or personal email values")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        controls_json = json.dumps(sorted(set(control_ids)))
        payload = (
            f"{now}|{VERSION}|{lifecycle_stage}|{organization}|{engagement_id or ''}|"
            f"{actor_role}|{agent_id or ''}|{verdict}|{controls_json}|{summary}"
        )
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        with closing(sqlite3.connect(self.db_path)) as conn:
            cur = conn.execute(
                """INSERT INTO policy_audit
                   (recorded_at, policy_version, lifecycle_stage, organization, engagement_id,
                    actor_role, agent_id, verdict, control_ids, summary, fingerprint)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (now, VERSION, lifecycle_stage, organization, engagement_id,
                 actor_role, agent_id, verdict, controls_json, summary, digest),
            )
            conn.commit()
            row_id = cur.lastrowid
        return {
            "id": row_id,
            "recorded_at": now,
            "policy_version": VERSION,
            "verdict": verdict,
            "control_ids": sorted(set(control_ids)),
            "fingerprint": digest,
        }

    def list_entries(self, *, organization: str | None = None, limit: int = 50) -> list[dict[str, object]]:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            if organization:
                rows = conn.execute(
                    "SELECT * FROM policy_audit WHERE organization = ? ORDER BY id DESC LIMIT ?",
                    (organization, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM policy_audit ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [{**dict(r), "control_ids": json.loads(r["control_ids"])} for r in rows]


# ---- Exact Decimal prior-window sigma scoring (origin/main design preserved) ----

def _finite(number):
    try:
        return type(number) in (float, int) and math.isfinite(number)
    except OverflowError:
        return False


@dataclass(frozen=True)
class RiskBands:
    """An explicit, versioned pair of adverse standard-deviation thresholds."""

    version: str
    yellow: float
    red: float

    def __post_init__(self):
        if not (isinstance(self.version, str) and self.version.strip() and
                _finite(self.yellow) and _finite(self.red) and 0 < self.yellow < self.red):
            raise ValueError("Provide a rule version and finite bands with 0 < yellow < red.")


FICTIONAL_BANDS = RiskBands("Fictional Demo Template v1", 1, 2)


def score_risk(values, *, adverse, bands=None):
    """One verified, ordered window; the last point is never part of its own baseline."""
    if adverse not in ("up", "down"):
        raise ValueError("Specify the adverse direction: up or down.")
    if bands is not None and not isinstance(bands, RiskBands):
        raise ValueError("Use versioned risk bands or leave them unset.")
    series = tuple(values)
    prior = series[:-1]
    current = series[-1] if series else None
    result = {
        "version": VERSION, "n": len(prior), "provisional": len(prior) < 6,
        "current": current if _finite(current) else None, "adverse": adverse,
        "mean": None, "sigma": None, "z": None, "adverse_z": None, "is_adverse": None,
        "bands": vars(bands).copy() if bands else None,
        "band": "Unknown" if bands else "Not established", "status": "Unknown",
        "flat_note": None,
    }
    if len(prior) < 2 or not all(map(_finite, prior)):
        return result
    # Compare the reported decimals, not binary approximations. For example,
    # 1.7 vs 1.4, 1.5, 1.6 is exactly +2 sigma, not just below the red edge.
    with localcontext() as context:
        context.prec = 40
        baseline = [Decimal(str(value)) for value in prior]
        mean = statistics.mean(baseline)
        sigma = statistics.stdev(baseline)
        if not math.isfinite(float(sigma)) or (sigma and not float(sigma)):
            return result
        result.update(mean=float(mean), sigma=float(sigma))
        if result["current"] is None:
            return result
        shift = Decimal(str(current)) - mean
        result["is_adverse"] = shift > 0 if adverse == "up" else shift < 0
        if sigma == 0:
            result["status"] = "Shift from flat baseline" if shift else "Flat at baseline"
            result["flat_note"] = (
                "Baseline spread is 0 (flat); sigma bands do not apply — inspect status and is_adverse instead."
            )
            return result
        z = float(shift / sigma)
    if not _finite(z):
        return result
    directed = z if adverse == "up" else -z
    result.update(status="Scored", z=z, adverse_z=directed)
    if bands:
        result["band"] = "Red" if directed >= bands.red else "Yellow" if directed >= bands.yellow else "Green"
    return result

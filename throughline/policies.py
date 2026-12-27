"""TL-GOV-006: deterministic checks for local fictional intake and verified series."""

import math
import re
import statistics
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, localcontext


VERSION = "1.1.0"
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


# Normalize separators and case, including camelCase and full-width header variants.
_LABELS = (
    (HEALTH, re.compile(r"patient|medicalrecord|mrn|diagnos|visitdate|dateofvisit|encounter|"
                        r"clinicalnote|healthrecord|42cfr|substanceuse|insuranceid|chartnumber|^phi$")),
    (PAYMENT, re.compile(r"creditcard|debitcard|cardnumber|cardno|cardholder|payment|password|"
                         r"passcode|credential|apikey|accesstoken|bankaccount|accountnumber|"
                         r"accountno|routing|iban|cvv|cvc|^pan$|^card$|^acct(number|no)$")),
    (PERSONAL, re.compile(r"ssn|socialsecurity|passport|governmentid|nationalid|driverlicen|"
                          r"taxid|address|email|phone|contact|birth|^dob$|fullname|firstname|"
                          r"lastname|employeeid|tenantname|^name$|^pii$")),
)
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_ID = re.compile(r"(?<!\d)(?:\d{3}[ -]\d{2}[ -]\d{4}|\d{9,12})(?!\d)|[^\s@]+@[^\s@]+")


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
        if _CARD.search(text):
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
            return result
        z = float(shift / sigma)
    if not _finite(z):
        return result
    directed = z if adverse == "up" else -z
    result.update(status="Scored", z=z, adverse_z=directed)
    if bands:
        result["band"] = "Red" if directed >= bands.red else "Yellow" if directed >= bands.yellow else "Green"
    return result

"""Centralized, version-controlled configuration registry for ThroughLine.

Separates stable Tier 1 business logic (`throughline/*.py`) from changeable operational
configurations (`config/`): platform invariants, industry profiles, organization manifests,
data mappings, statistical guardrails/thresholds, workflow profiles, and approved AI/MCP manifests.

Fails closed on invalid schemas, broken cross-references, weakened safety invariants, or
symlinks escaping the repository. Never stores secrets or real client records.
"""

from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

from .database import ROOT

CONFIG_ROOT = ROOT / "config"
SYNTHETIC_MAPPINGS = ROOT / "synthetic" / "mappings"


class ConfigRegistryError(ValueError):
    """Raised when any centralized configuration file fails validation (fail closed)."""


def _digest(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _read_json(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ConfigRegistryError(f"missing or symlinked config file: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigRegistryError(f"invalid JSON in {path.name}: {exc}") from None
    if not isinstance(data, dict):
        raise ConfigRegistryError(f"{path.name} must contain a JSON object")
    return data


def _load_folder(folder: Path) -> dict[str, dict]:
    if not folder.is_dir():
        return {}
    out: dict[str, dict] = {}
    for p in sorted(folder.glob("*.json")):
        item = _read_json(p)
        key = str(item.get("id") or item.get("client") or p.stem)
        if key in out:
            raise ConfigRegistryError(f"duplicate config id '{key}' in {folder.name}/")
        out[key] = {**item, "_file": p.relative_to(folder.parent).as_posix(), "_digest": _digest(item)}
    return out


def mapping_path(name: str, config_root: Path = CONFIG_ROOT) -> Path:
    """Resolve a client mapping file cleanly from config/mappings/ first, then synthetic/mappings/."""
    if not re.fullmatch(r"[A-Z][A-Z0-9-]{0,30}", name or ""):
        raise ConfigRegistryError("invalid mapping identifier")
    for base in (config_root / "mappings", SYNTHETIC_MAPPINGS):
        candidate = base / f"{name}.json"
        if candidate.is_file() and not candidate.is_symlink():
            return candidate
    raise ConfigRegistryError(f"no client mapping file for {name}")


def load_all(config_root: Path = CONFIG_ROOT) -> dict[str, object]:
    """Load and cross-validate every centralized config file; fails closed on any broken reference or weakened invariant."""
    platform = _read_json(config_root / "platform.json")
    mcp_models = _read_json(config_root / "mcp-and-models.json")
    profiles = _load_folder(config_root / "profiles")
    thresholds = _load_folder(config_root / "thresholds")
    workflows = _load_folder(config_root / "workflows")
    organizations = _load_folder(config_root / "organizations")

    # Platform safety invariants (fail closed if weakened)
    if platform.get("manual_fallback_required") is not True:
        raise ConfigRegistryError("platform.json must enforce manual_fallback_required=true")
    if platform.get("loopback_only") is not True:
        raise ConfigRegistryError("platform.json must enforce loopback_only=true until hosting is approved")
    if mcp_models.get("manual_fallback_required") is not True:
        raise ConfigRegistryError("mcp-and-models.json must enforce manual_fallback_required=true")
    if mcp_models.get("mcp_limits", {}).get("loopback_only") is not True:
        raise ConfigRegistryError("mcp-and-models.json must enforce loopback_only=true")

    # Validate workflows
    for wid, wf in workflows.items():
        if wf.get("require_three_backtests") is not True:
            raise ConfigRegistryError(f"workflow '{wid}' cannot disable require_three_backtests")
        if wf.get("require_human_approval") is not True:
            raise ConfigRegistryError(f"workflow '{wid}' cannot disable require_human_approval")

    # Validate organizations and cross-references
    for oid, org in organizations.items():
        for req in ("id", "name", "firm", "profile", "data_folder", "mapping", "guardrails", "workflow"):
            if not org.get(req):
                raise ConfigRegistryError(f"organization '{oid}' missing required field '{req}'")
        if org["profile"] not in profiles:
            raise ConfigRegistryError(f"organization '{oid}' references unknown profile '{org['profile']}'")
        if org["guardrails"] not in thresholds:
            raise ConfigRegistryError(f"organization '{oid}' references unknown guardrails '{org['guardrails']}'")
        if org["workflow"] not in workflows:
            raise ConfigRegistryError(f"organization '{oid}' references unknown workflow '{org['workflow']}'")
        # Confirm mapping file resolves
        mapping_path(org["mapping"], config_root=config_root)
        # Validate data_folder stays relative and safe
        df = str(org["data_folder"])
        if df != "." and (df.startswith("/") or ".." in Path(df).parts):
            raise ConfigRegistryError(f"organization '{oid}' has unsafe data_folder '{df}'")

    bundle = {
        "platform": {**platform, "_digest": _digest(platform)},
        "mcp_and_models": {**mcp_models, "_digest": _digest(mcp_models)},
        "profiles": profiles,
        "thresholds": thresholds,
        "workflows": workflows,
        "organizations": organizations,
    }
    bundle["bundle_digest"] = _digest({
        "platform": bundle["platform"]["_digest"],
        "mcp_and_models": bundle["mcp_and_models"]["_digest"],
        "profiles": {k: v["_digest"] for k, v in profiles.items()},
        "thresholds": {k: v["_digest"] for k, v in thresholds.items()},
        "workflows": {k: v["_digest"] for k, v in workflows.items()},
        "organizations": {k: v["_digest"] for k, v in organizations.items()},
    })
    return bundle


def data_folders(config_root: Path = CONFIG_ROOT) -> dict[str, str]:
    """Return firm -> data_folder mapping derived dynamically from config/organizations/."""
    bundle = load_all(config_root)
    return {org["firm"]: org["data_folder"] for org in bundle["organizations"].values()}


def organization_for(org_id_or_firm: str, config_root: Path = CONFIG_ROOT) -> dict | None:
    """Look up a validated organization config by org ID (e.g., ORG-4) or firm code (e.g., BEACON)."""
    bundle = load_all(config_root)
    key = str(org_id_or_firm or "").strip().upper()
    if key in bundle["organizations"]:
        return bundle["organizations"][key]
    for org in bundle["organizations"].values():
        if str(org["firm"]).upper() == key:
            return org
    return None


def guardrail_config(ref_or_org: str, config_root: Path = CONFIG_ROOT):
    """Build a learning_engine.GuardrailConfig from a threshold ID or organization/firm code."""
    from . import learning_engine

    bundle = load_all(config_root)
    thresholds = bundle["thresholds"]
    raw = thresholds.get(ref_or_org)
    if raw is None:
        org = organization_for(ref_or_org, config_root=config_root)
        if org:
            raw = thresholds[org["guardrails"]]
    if raw is None:
        raw = thresholds["guardrails-standard-6m"]
    return learning_engine.GuardrailConfig(
        config_version=str(raw["config_version"]),
        adverse_direction=str(raw.get("adverse_direction", "down")),
        min_history_for_forecast=int(raw.get("min_history_for_forecast", 4)),
        provisional_below=int(raw.get("provisional_below", 6)),
        lookback_window=int(raw.get("lookback_window", 6)),
        damping=Decimal(str(raw.get("damping", "0.85"))),
        max_forecast_error_pct=Decimal(str(raw.get("max_forecast_error_pct", "15.0"))),
        divergence_min_points=int(raw.get("divergence_min_points", 4)),
        divergence_min_rel_shift_a_pct=Decimal(str(raw.get("divergence_min_rel_shift_a_pct", "10.0"))),
        divergence_min_abs_shift_b=Decimal(str(raw.get("divergence_min_abs_shift_b", "2.0"))),
        warning_band=Decimal(str(raw["warning_band"])) if raw.get("warning_band") is not None else None,
        critical_band=Decimal(str(raw["critical_band"])) if raw.get("critical_band") is not None else None,
        negotiated_auto_workflows=tuple(raw.get("negotiated_auto_workflows", ())),
    )


def supports_reporting_automation(firm: str, config_root: Path = CONFIG_ROOT) -> bool:
    """Return True when the organization's configured profile supports property reporting automation."""
    bundle = load_all(config_root)
    org = organization_for(firm, config_root=config_root)
    if not org:
        return False
    profile = bundle["profiles"].get(org["profile"], {})
    return bool(profile.get("supports_reporting_automation", False))


def summary(config_root: Path = CONFIG_ROOT) -> dict[str, object]:
    """Client-data-free configuration summary for the Internal System Management Center."""
    bundle = load_all(config_root)
    return {
        "valid": True,
        "bundle_digest": bundle["bundle_digest"],
        "platform": {
            "version": bundle["platform"]["version"],
            "mode": bundle["platform"]["mode"],
            "ai_enabled": bundle["platform"]["ai_enabled"],
            "mcp_enabled": bundle["platform"]["mcp_enabled"],
            "manual_fallback_required": bundle["platform"]["manual_fallback_required"],
            "loopback_only": bundle["platform"]["loopback_only"],
            "scorecard_kpis_active": bundle["platform"]["scorecard_kpis_active"],
            "digest": bundle["platform"]["_digest"][:12],
        },
        "mcp_and_models": {
            "version": bundle["mcp_and_models"]["version"],
            "live_mcp_enabled": bundle["mcp_and_models"]["live_mcp_enabled"],
            "live_ai_enabled": bundle["mcp_and_models"]["live_ai_enabled"],
            "default_stage": bundle["mcp_and_models"]["default_stage"],
            "approved_local_models": [m["id"] for m in bundle["mcp_and_models"].get("approved_local_models", [])],
            "digest": bundle["mcp_and_models"]["_digest"][:12],
        },
        "profiles": sorted(bundle["profiles"]),
        "thresholds": {k: v["config_version"] for k, v in bundle["thresholds"].items()},
        "workflows": sorted(bundle["workflows"]),
        "organizations": [
            {
                "id": o["id"], "firm": o["firm"], "profile": o["profile"],
                "data_folder": o["data_folder"], "mapping": o["mapping"],
                "guardrails": o["guardrails"], "workflow": o["workflow"],
                "sensitivity_tier": o.get("sensitivity_tier", "high_sensitivity"),
                "suppression_floor": o.get("suppression_floor", 5),
                "digest": o["_digest"][:12],
            }
            for o in bundle["organizations"].values()
        ],
    }

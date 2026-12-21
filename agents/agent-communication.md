# ThroughLine | Agent communication

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [agent rule](../agent-rule.md)

How one capability asks another for work, and how a future MCP adapter would ask ThroughLine. The contract is implemented in [`throughline/capabilities.py`](../throughline/capabilities.py) (`request`, `Gateway`) and tested in [`tests/test_capabilities.py`](../tests/test_capabilities.py).

## Request envelope

| Field | Meaning |
|---|---|
| `request_id` | Unique text, 8 to 64 characters. Reusing it returns the earlier result marked `duplicate`; reusing it for a different request fails. |
| `correlation_id` | Ties the steps of one workflow together. |
| `tool` | A registered gateway tool, which names its capability. |
| `interface_version` | Must be one the registry supports (now `1`). |
| `params` | Text values the tool accepts; anything else is refused. |
| `chain` | Capabilities this request already passed through; at most two, and a capability may not call itself. |

There is deliberately **no identity field**. The person, organization, role and scopes come from the signed-in session the caller holds, and the server checks them again on every protected operation. A request that carries `user`, `role`, `organization`, `firm`, `scopes` or similar is refused as `unauthorized`.

## Result envelope

`request_id`, `correlation_id`, `tool`, `capability`, `interface_version`, `status`, `output`, `warnings`, `errors`, `duplicate`.

| Status | Meaning | Existing meanings mapped to it |
|---|---|---|
| successful | Done; output is verified data | `success`, `ready`, accepted delivery, HTTP 200 |
| held | Stopped on purpose; evidence differs or is incomplete | held or quarantined delivery, verification hold, HTTP 409 |
| incomplete | Started, not finished; safe to resume | running, interrupted, partial |
| failed | Invalid request or error; nothing changed | `failed`, `fail`, `error`, HTTP 400 and 5xx |
| unauthorized | Not allowed for this session | HTTP 401 and 403, identity in a request |
| unsupported | Unknown tool, version or route; too deep a chain | HTTP 404 and 405 |
| pending_review | Waiting for an analyst or founder | run results "ready for analyst review" |

## Dependency graph

Each capability may call only the capabilities it lists in `depends_on` in the [registry](agent-registry.md). The graph is checked for cycles. The [run orchestrator](orchestration/workflow-orchestrator.md) is the only capability that sequences a whole workflow, and it never calculates.

## Reliability

Retries are safe because intake, loading, monitoring and alerts are idempotent. Duplicate requests are recognized by `request_id` and duplicate deliveries by fingerprint. A failed dependency stops downstream work, and earlier results remain. An unreachable workspace returns `failed` with "nothing was changed". Timeouts are the transport's (30 seconds on the server). Cancellation means not sending the next step; a running orchestrator stage finishes or is resumed by the next run. The gateway's audit keeps request ids, tools and statuses, never parameter values or outputs.

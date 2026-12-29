# ThroughLine | Capabilities

**Version:** 1.2 · **Revision date:** December 28, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [Operational Stage 0-7 decision](../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [Sandbox MCP & Continuous Learning decision](../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), and [agent rule](../agent-rule.md)

Each file here specifies one ThroughLine capability: what it is for, where it sits in the **Operational Stage 0–7 Lifecycle** (starting with governance and data intake/organization first and closing the self-learning loop at Stage 6), what it may and may not do, how it fails, and how it is tested. They are **specifications, not AI subagents**. Code does the work, and the server enforces permissions; nothing in these files grants access.

- [Agent standard](agent-standard.md): the required template (including Operational Stage and historical Originating build phase).
- [Lifecycle and cross-phase testing](agent-lifecycle.md): the Operational Stage 0–7 flow, how ThroughLine learns from itself, how historical build phases (`Phase 0`–`4.5`) map onto those stages, and which tests tie them together.
- [Communication](agent-communication.md): the request and result contract between capabilities.
- [MCP readiness](mcp-readiness.md): how the offline Stage A sandbox adapter (`throughline/mcp_sandbox.py`) works today and how a future, separately approved live MCP adapter would reach approved capabilities, plus ThroughLine and client readiness prerequisites.
- [MCP extensions scope requirements](mcp-scope-requirements.md): authoritative scope classes, design invariants, sensitivity-tiered AI routing, technical limits, and the three-stage growth path from offline sandbox (Stage A) to certified live MCP (Stage C).
- [Registry](agent-registry.md): generated from [registry.json](registry.json), the authoritative list.

Check everything: `python3 -m throughline capabilities check`. After editing `registry.json`, run `python3 -m throughline capabilities render`.

The [registry](agent-registry.md) lists every capability with its status, originating build phase, and specification. It is generated, so this page keeps no second list that could go out of date.

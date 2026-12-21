# ThroughLine | Capabilities

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [agent rule](../agent-rule.md)

Each file here specifies one ThroughLine capability: what it is for, what it may and may not do, how it fails and how it is tested. They are **specifications, not AI subagents**. Code does the work, and the server enforces permissions; nothing in these files grants access.

- [Agent standard](agent-standard.md): the required template.
- [Lifecycle and cross-phase testing](agent-lifecycle.md): how every capability is built, kept and retired, and which tests tie the phases together.
- [Communication](agent-communication.md): the request and result contract between capabilities.
- [MCP readiness](mcp-readiness.md): how a future, separately approved MCP adapter would reach approved capabilities.
- [Registry](agent-registry.md): generated from [registry.json](registry.json), the authoritative list.

Check everything: `python3 -m throughline capabilities check`. After editing `registry.json`, run `python3 -m throughline capabilities render`.

The [registry](agent-registry.md) lists every capability with its status, phase and specification. It is generated, so this page keeps no second list that could go out of date.

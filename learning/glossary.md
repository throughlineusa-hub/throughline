# ThroughLine glossary

| Term | Meaning in this project |
|---|---|
| Markdown (`.md`) | Plain text with formatting marks for titles, lists, links and tables. |
| JSONC | A settings format that allows comments. OpenCode reads `opencode.jsonc` for project settings. |
| Git | A tool for recording versions of project files. A saved version is called a commit. |
| Commit ID | The identifier of one saved version. Compare it on two machines before investigating different results. |
| Environment | The hardware, operating system, tools and settings available to run a program. |
| Portability | How easily the same source runs in another environment. The fictional calculation uses standard Python; the PDF builder needs Mac frameworks. |
| Dependency | Something a program needs to run. The PDF builder needs the PDFKit framework supplied by macOS. |
| Standard library | The collection of features installed with a programming language, such as Python's CSV reader. |
| Push | Sending local Git commits to a remote repository. A local commit saves the work on this computer; pushing shares the commits with the remote. |
| Renderer | A program that turns source material into a finished document. Our PDF renderers lay out the text, tables and diagrams from Markdown. |
| Decision log | A record of what was decided, by whom, why and when to reconsider. ThroughLine's project log is separate from clients’ decision records. |
| Repository | The project files and the version history Git manages. |
| Product overview | A standalone introduction to an offering. It explains who it helps, how it works and when to use it. |
| Executive summary | A short account of a specific report or proposal. It highlights the main finding or recommendation, the evidence, tradeoffs and the decision requested. |
| MVP | Minimum viable product: the smallest service or product that can test a useful decision. Here, one firm's maintenance review covers two portfolios. |
| Data-readiness assessment | A check during setup of whether approved records contain reliable information for the decision. |
| Work order | A request to perform maintenance. One request can have many recorded steps, including reassignments. |
| Timestamp | The date and time a step occurred, including its time zone or offset. It may differ from when someone entered it. |
| Median | Middle of sorted values, averaging the middle pair if there is an even number. The median of 8, 10 and 28 hours is 10 hours. |
| P90 | The 90th percentile. For this project, sort known durations and take the value at 90% of the count rounded up, counting from 1. |
| KPI | Key performance indicator: a measure chosen to track progress toward a goal. |
| Baseline | The starting value measured before a change, such as hours spent preparing a report each week. |
| Balancing measure | A check for an unintended consequence, such as whether repairs reopen more often when they are closed faster. |
| SQL | Structured Query Language: a way to ask a database for results, such as hours per contract. |
| Join | A way to link related records, such as a time entry and its contract, using a shared identifier. |
| MCP | Model Context Protocol: a standard way for an AI application to use tools and retrieve context. The connected systems still need to enforce permissions. |
| Synthetic data | Invented records designed to exercise realistic situations without using client information. |
| AI agent | Software that can choose among permitted tools to complete an assigned task, such as comparing missing counts with the share missing. |
| Denominator | The number below the line in a fraction. For the share of closed requests missing a visit time, count all closed requests, not assignment events. |
| Percentage point | The difference between percentages. A drop from 20% to 15% is a decrease of 5 percentage points. |
| Orchestration | Coordinating tasks, such as checking data before generating a report and routing exceptions for review. |
| Database schema | A description of the records in a database and how they relate. One work order can have several event records. |
| Acceptance testing | The client checks a proposed report against a real decision using fictional records before authorizing live use. |
| Leading question | A question that suggests the answer you want. “Would a dashboard save you time?” steers the conversation toward a dashboard. “How did you get that answer last time?” leaves the solution open. |

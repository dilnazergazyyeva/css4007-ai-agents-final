# Research Paper Selection — Semester Week 14 (A level)

## Title

Beyond Single-Model Injection: A Threat Model and Defense Architecture for Prompt Injection in Multi-Agent Systems

## Authors

Rudrendu Kumar Paul, Sourav Nandy

## Original Public Release Date

19 September 2026 (arXiv v1). This is inside the allowed window of 22 June–22 December 2026.

## Paper Link

https://arxiv.org/abs/2609.22949

## Relevance and Technical Contribution

The paper is about prompt injection in LLM agent systems that use tools. The authors build a threat model with 14 attack vectors in four groups: direct injection through user input, indirect injection through tool outputs, injection through messages between agents, and cascading injection through the orchestrator. They test all vectors against a system of 6 agents. They report that 67% of the agents are vulnerable to at least one scope violation even with system-prompt guardrails, and that injection through tool outputs succeeds in 43% of attempts. They then propose four architectural defenses (message signing with provenance tracking, input/output sanitization at agent boundaries, privilege-scoped tool access per agent role, and anomaly detection on agent communication). Together these reduce the overall injection success rate from 31.2% to 4.2%.

This is relevant to my project, the Deadline Planner Agent, even though my agent is a single agent. My A-level guardrails use the same ideas: tool results are treated as untrusted data, and permissions are enforced in application code, not only in the prompt. The paper gives numbers that support this design: prompt-level guardrails alone were not enough, while privilege-scoped tool access removed privilege escalation completely.

## Figure, Algorithm, or Experiment to Explain

The main experiment: 14 attack vectors tested against a 6-agent system, with the injection success rate measured before and after the four defenses (31.2% → 4.2%). I will focus on the privilege-scoped tool access defense and connect it to my own permission rules in `src/tools.py` (a tool runs only if its arguments are valid and the permission check passes in code).

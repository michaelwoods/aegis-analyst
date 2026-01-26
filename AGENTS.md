# Aegis Analyst - Agent Documentation

This document outlines the internal architecture and agentic patterns used by the Aegis Analyst.

## The Semantic Pipeline

Aegis Analyst implements a **Tiered Correlation Architecture**:

### Tier 1: Perception (Vision)
- **Primary Source:** Frigate native GenAI (Ollama/OpenAI).
- **Fallback:** Internal `InferenceEngine` using local VLM (LLaVA/Moondream).
- **Goal:** Transform pixels into a raw narrative description.

### Tier 2: Investigation (Correlation)
- **Agent:** `agent.py` processes Frigate **Review Items**.
- **Context:** Queries Home Assistant for state history around the time of detection.
- **Synthesis:** LLM correlates Tier 1 vision with HA context (e.g., "Person arrived" + "Door unlocked").
- **Persistence:** Results are stored in SQLite (`data/aegis_analyst.db`) to ensure every event is processed exactly once.

### Tier 3: Reporting (Synthesis)
- **Analyst:** `aegis_analyst/analyst.py` uses a Map-Reduce strategy.
- **Source:** Summarizes the Tier 2 "Enriched Narratives" from the database.
- **Outcome:** A cohesive, narrative daily security briefing.

## 3. Development Guidelines

- **Statelessness:** The agent is designed to be stateless. Persistence is handled by Frigate (history) and Home Assistant (state).
- **Documentation Maintenance:** Always keep `README.md`, `AGENTS.md`, and `TODO.md` updated as features, architecture, and environment change.
- **Thorough Testing:** Rigorous testing is paramount to ensure agentic reasoning is functional and effective. All new features must include unit tests in the `tests/` directory, utilizing mocks for external API calls. Integration tests should be used to verify complex multi-stage pipelines.
- **Engineering Best Practices:** Adhere to standard software engineering best practices, including the use of virtual environments (`venv`) for dependency isolation, proper git commit discipline, and modular code design. This ensures project correctness and long-term maintainability.
- **Commit Cadence:** Always commit changes immediately after successful implementation and verification. Never omit the commit step to ensure a clear and recoverable history.
- **Git Workflow:** Always start a task by checking out and pulling the latest `main` branch. Create feature branches only *after* ensuring your local `main` is up to date. This prevents developing on an invalid base and minimizes merge conflicts.
- **Environment:** Use the provided Docker environment to ensure dependency parity across development and edge deployments.

## 4. Future: MCP Integration
This agent is architected to transition into a **Model Context Protocol (MCP)** server.

### Transition Strategy
The core classes in `aegis_analyst/` are decoupled from the main execution loop to facilitate this move:
- **Resources:** `FrigateClient.get_events` and snapshots can be exposed as MCP Resources.
- **Tools:** `InferenceEngine.analyze` can be wrapped as an MCP Tool for interactive querying (e.g., "Describe the person in the driveway").
- **Exposure:** The logic can then be integrated into the `mcp-server-home-assistant` ecosystem or run as a standalone MCP server.
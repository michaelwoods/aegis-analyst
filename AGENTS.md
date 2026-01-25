# Aegis Analyst - Agent Documentation

This document outlines the internal architecture and agentic patterns used by the Aegis Analyst.

## 1. Agent Architecture

The Aegis Analyst follows a **Deterministic-to-Probabilistic Pipeline**. It bridges the gap between fixed object detection (Frigate) and semantic reasoning (Ollama VLMs).

### 1.1 Core Components

- **`FrigateClient` (The Observer):** 
  - Responsibility: Acts as the data ingestor. 
  - Pattern: **Robust Retrieval**. Polls for events and attempts to retrieve the best possible image evidence using a prioritized fallback chain (Snapshot -> Recording Frame -> Thumbnail).
- **`InferenceEngine` (The Reasoner):**
  - Responsibility: Interprets visual data into natural language.
  - Pattern: **Fail-over Inference**. Automatically downgrades to a more efficient model (`fallback_model`) if the primary model fails. Performs strict validation on image bytes (magic checks) to prevent upstream LLM crashes.
- **`HomeAssistantClient` (The Investigator):**
  - Responsibility: Fetches temporal context from Home Assistant's History API.
  - Pattern: **Resilient Querying**. Uses exponential backoff retries to handle API outages gracefully.
- **`SecurityAnalyst` (The Aggregator):**
  - Responsibility: Synthesizes a daily narrative report using LangChain.
  - Pattern: **Token Optimization**. Converts raw event data into a dense text format to maximize the context window of local LLMs.
- **`MqttPublisher` (The Reporter):**
  - Responsibility: Translates internal intelligence into user-facing entities via MQTT.
  - Pattern: **Granular Discovery**. Automatically creates individual sensors for statistics (`stat_person`) and a dedicated entity for the markdown report.

## 2. Decision Logic

### 2.1 Event Processing
The agent processes events in batches to protect GPU thermals on older hardware. 
1. **Filtering:** Events are filtered by `after` timestamp and specific `cameras`/`zones` defined in `config.yaml`.
2. **Analysis:** For each event, a prompt is dynamically constructed based on the detected label (e.g., "person", "car").

### 2.2 Fail-over Pattern
The `InferenceEngine` uses a try-except block around the primary model call. If a `requests` error or an Ollama error (like OOM) occurs:
1. It logs the failure.
2. It retries immediately using the `fallback_model`.
3. This ensures the "Daily Digest" is always generated, even if the primary model is too heavy for the current VRAM state.

## 3. Development Guidelines

- **Statelessness:** The agent is designed to be stateless. Persistence is handled by Frigate (history) and Home Assistant (state).
- **Documentation Maintenance:** Always keep `README.md`, `AGENTS.md`, and `TODO.md` updated as features, architecture, and environment change.
- **Thorough Testing:** Rigorous testing is paramount to ensure agentic reasoning is functional and effective. All new features must include unit tests in the `tests/` directory, utilizing mocks for external API calls. Integration tests should be used to verify complex multi-stage pipelines.
- **Engineering Best Practices:** Adhere to standard software engineering best practices, including the use of virtual environments (`venv`) for dependency isolation, proper git commit discipline, and modular code design. This ensures project correctness and long-term maintainability.
- **Commit Cadence:** Always commit changes immediately after successful implementation and verification. Never omit the commit step to ensure a clear and recoverable history.
- **Environment:** Use the provided Docker environment to ensure dependency parity across development and edge deployments.

## 4. Future: MCP Integration
This agent is architected to transition into a **Model Context Protocol (MCP)** server.

### Transition Strategy
The core classes in `aegis_analyst/` are decoupled from the main execution loop to facilitate this move:
- **Resources:** `FrigateClient.get_events` and snapshots can be exposed as MCP Resources.
- **Tools:** `InferenceEngine.analyze` can be wrapped as an MCP Tool for interactive querying (e.g., "Describe the person in the driveway").
- **Exposure:** The logic can then be integrated into the `mcp-server-home-assistant` ecosystem or run as a standalone MCP server.

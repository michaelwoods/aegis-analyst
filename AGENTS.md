# Video Analysis Agent (VAA) - Agent Documentation

This document outlines the internal architecture and agentic patterns used by the Video Analysis Agent.

## 1. Agent Architecture

The VAA follows a **Deterministic-to-Probabilistic Pipeline**. It bridges the gap between fixed object detection (Frigate) and semantic reasoning (Ollama VLMs).

### 1.1 Core Components

- **`FrigateClient` (The Observer):** 
  - Responsibility: Acts as the data ingestor. 
  - Pattern: Polls for state changes (events) within a specific temporal window.
- **`InferenceEngine` (The Reasoner):**
  - Responsibility: Interprets visual data into natural language.
  - Pattern: **Fail-over Inference**. It prioritizes high-fidelity reasoning (`llava:7b`) but automatically downgrades to a more efficient model (`moondream`) when hardware constraints (6GB VRAM) are reached.
- **`HomeAssistantPublisher` (The Reporter):**
  - Responsibility: Translates internal intelligence into user-facing entities.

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
- **Environment:** Use the provided Docker environment to ensure dependency parity across development and edge deployments.

## 4. Future: MCP Integration
This agent is architected to transition into a **Model Context Protocol (MCP)** server.
- **Resources:** Frigate snapshots will be exposed as MCP Resources.
- **Tools:** The Inference Engine will be exposed as an MCP Tool for interactive querying (e.g., "Describe the person in the driveway").

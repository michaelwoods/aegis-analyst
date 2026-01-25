# Aegis Analyst: Project Roadmap

## Phase 1: Foundation & Dependencies (Completed)
- [x] Update `requirements.txt` with `langchain`, `langchain-community`.
- [x] Switch testing framework to `pytest`.
- [x] Refactor `config.py` and `config.example.yaml` to support new architecture.

## Phase 2: Core Components (Completed)
- [x] **Home Assistant Client (`aegis_analyst/ha_client.py`)** (REST API)
- [x] **Analyst Agent (`aegis_analyst/analyst.py`)** (LangChain LCEL)
- [x] **Inference Engine Update** (Multi-frame support)

## Phase 3: Orchestration (Completed)
- [x] Refactor `agent.py` to implement the Perception -> Investigation -> Reporting pipeline.
- [x] Implement MQTT Publishing with Auto-Discovery.

## Phase 4: Testing & Verification (Completed)
- [x] Unit Tests (`tests/`) mocking HA, LangChain, and Frigate.
- [x] Integration Test (`tests/integration/`) simulating full pipeline.

## Phase 5: Correctness & Automation (Completed)
- [x] **Automation:** Create a `Makefile` to enforce a standard "Check Loop" (Lint + Type Check + Test).
- [x] **Robustness:** Replace `print()` with structured `logging`.
- [x] **Failure Handling:** Harden `HomeAssistantClient` with retry logic (`tenacity`).
- [x] **Type Safety:** Introduce Pydantic models for `FrigateEvent` and `EnrichedEvent` to replace raw dictionaries.

## Phase 6: Refinement & Optimization
- [ ] **Prompt Tuning:** Refine the `SecurityAnalyst` prompt.
    - [x] **Seamless Reports:** Ensure the final output hides any mention of "Batch" or "Chunk" processing.
    - [x] **Context Enrichment:** Include the specific timeframe and camera location as explicit inputs to the reporting context.
- [ ] **Performance:** Profile the agent on edge hardware.
- [x] **Frigate GenAI support:** Skip local VLM if Frigate already provided a description.

## Phase 7: Advanced Features
- [ ] **Highlight Camera:** Implement an MQTT camera in Home Assistant that cycles through analysis snapshots.
- [x] **Frigate Enrichment:** Write analysis results back to Frigate events (sub_label/description).
- [ ] **Facial Recognition:** Integrate person identification using Frigate's GenAI tools.
- [ ] **License Plate Recognition (LPR):** Add LPR processing for vehicle events.
- [ ] Support for multiple Frigate instances.
- [x] Add a CICD GitHub Actions workflow to publish a Docker image.
- [x] **MQTT Cleanup:** Implement logic to clear orphaned Home Assistant entities (via empty discovery payloads) when names change or statistics are no longer tracked.
- [ ] Implement a simple web UI for history and manual reports.

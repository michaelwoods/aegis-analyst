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

## Phase 8: Event-Driven Persistence & Frigate Review Integration (Completed)

- [x] **State Persistence:** Implement a SQLite database to track processed events.

    - [x] Store `event_id`, `camera`, `label`, `timestamp`, `ai_description`, and `processed_flag`.

    - [x] Migrate MQTT discovery key cache from JSON to SQLite for unified persistence.

- [x] **Event-Driven Analysis:** Transition from hourly batches to a "Continuous Polling" model (e.g., every 1-5 minutes).

    - [x] Only process events that haven't been marked as `processed` in the DB.

- [x] **Hierarchical Summarization (Recursive Reporting):**

    - [x] Update the Daily Report generator to summarize the *AI descriptions* stored in the DB rather than re-processing raw event metadata.

- [x] **Frigate Review Augmentation:**

    - [x] Use the AI to set `sub_label` for immediate visual feedback in the "Review" UI.

    - [x] Add logic to "promote" important events by setting specific sub-labels (e.g., "ALERT: Unrecognized Person").

- [x] **Improved Write-back Handling:**

    - [x] Handle 422 errors from Frigate (likely due to sub-label length limits or API payload differences).

    - [x] Ensure AI descriptions are truncated if targeting `sub_label`.

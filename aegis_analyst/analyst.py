import logging
from datetime import datetime

from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM

from aegis_analyst.config import OllamaConfig

logger = logging.getLogger(__name__)


class SecurityAnalyst:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.llm = OllamaLLM(base_url=config.url, model=config.text_model)

        # 1. Chunk Summary Prompt (The "Map" step)
        self.chunk_prompt = PromptTemplate(
            input_variables=["events_text"],
            template="""
            You are a security assistant. Summarize the following batch of security events concisely.
            Focus on capturing the key actions and any interesting details.
            
            EVENTS:
            {events_text}
            
            YOUR TASK:
            Output a concise bulleted list of what happened in this batch.
            """,
        )

        # 2. Final Synthesis Prompt (The "Reduce" step)
        self.summary_prompt = PromptTemplate(
            input_variables=["summaries", "stats_text"],
            template="""
            You are a professional Security Analyst for a smart home. 
            Below are summaries of security events detected by cameras today across different time periods.
            
            RAW STATISTICS:
            {stats_text}

            EVENT SUMMARIES:
            {summaries}
            
            YOUR TASK:
            1. Provide a concise, narrative summary of the day's activity.
            2. Incorporate the raw statistics provided into a clear section.
            3. Highlight interesting facts or potential security concerns (e.g., "A fox was seen", "The front door was opened right after a person arrived").
            4. Use a professional yet conversational tone.
            5. STRICTLY FORBIDDEN: Do not provide recommendations (e.g., "I recommend setting up alerts"), generic advice (e.g., "monitor the footage"), or ask for further instructions. Just report the facts.
            6. DO NOT add any notes, apologies, or meta-commentary about the data quality or your inability to find specific details. If information is missing, simply omit that specific bullet point or state "Not observed" without explanation.
            
            FORMAT:
            - **Summary**: (General overview)
            - **Statistics**: (Bullet points based on raw statistics)
            - **Key Findings**: (Interesting observations)
            """,
        )

        # 3. Short Summary Prompt (For sub_label)
        self.short_summary_prompt = PromptTemplate(
            input_variables=["description"],
            template="""
            You are a security assistant. Summarize the following AI description into a very short phrase (max 10 words).
            Focus on the most important identifier or action.
            
            DESCRIPTION:
            {description}
            
            YOUR TASK:
            Output ONLY the short phrase.
            """,
        )

        # 4. Semantic Analysis Prompt (The "Investigation" step - Tier 2)
        self.semantic_prompt = PromptTemplate(
            input_variables=["vision_description", "ha_context"],
            template="""
            You are a professional Security Analyst. Your task is to correlate a visual description from a camera with smart home sensor data.
            
            VISION DESCRIPTION:
            {vision_description}
            
            HOME ASSISTANT CONTEXT:
            {ha_context}
            
            YOUR TASK:
            1. Synthesize the visual evidence and the sensor data into a single, cohesive narrative sentence.
            2. If the sensors explain the action (e.g. "Person arrived" + "Door unlocked"), mention the correlation.
            3. If the sensors are irrelevant, focus on the visual evidence.
            4. Keep it concise and objective.
            
            Example: "A person in a red jacket arrived at the front door, which was unlocked shortly after."
            """,
        )

        self.chunk_chain = self.chunk_prompt | self.llm
        self.summary_chain = self.summary_prompt | self.llm
        self.short_summary_chain = self.short_summary_prompt | self.llm
        self.semantic_chain = self.semantic_prompt | self.llm

    def _format_events_to_text(self, events: list[dict]) -> str:
        """Convert list of event dicts into a token-efficient text format."""
        lines = []
        for e in events:
            context_str = ""
            if e.get("context"):
                active_context = []
                for entity, history in e["context"].items():
                    if history:
                        active_context.append(
                            f"{entity.split('.')[-1]}={history[0].get('state')}"
                        )
                if active_context:
                    context_str = f" [Ctx: {', '.join(active_context)}]"

            line = (
                f"- [{e.get('time_str')}] {e.get('event', {}).get('camera')}: "
                f"{e.get('event', {}).get('label')} - {e.get('description')}{context_str}"
            )
            lines.append(line)
        return "\n".join(lines)

    def _format_persisted_events_to_text(self, events: list[dict]) -> str:
        """Convert list of persisted review dicts into a token-efficient text format."""
        lines = []
        for e in events:
            # Persistent format from DB uses slightly different keys
            ts = e.get("timestamp", 0)
            time_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
            line = (
                f"- [{time_str}] {e.get('camera')}: "
                f"{e.get('severity')} - {e.get('ai_description')}"
            )
            lines.append(line)
        return "\n".join(lines)

    def summarize_description(self, description: str) -> str:
        """Generate a very short summary of a description."""
        try:
            return self.short_summary_chain.invoke({"description": description}).strip()
        except Exception as e:
            logger.error(f"Error summarizing description: {e}")
            return description[:50]

    def analyze_event(self, vision_description: str, ha_context: dict) -> str:
        """Perform Tier 2 semantic analysis by correlating vision and sensor data."""
        # Format HA context for the prompt
        context_lines = []
        for entity, history in ha_context.items():
            if history:
                # Get the most recent state in this window
                state = history[0].get("state")
                context_lines.append(f"{entity.split('.')[-1]}={state}")
        
        ctx_str = ", ".join(context_lines) if context_lines else "No relevant sensor activity."
        
        try:
            return self.semantic_chain.invoke({
                "vision_description": vision_description,
                "ha_context": ctx_str
            }).strip()
        except Exception as e:
            logger.error(f"Error during semantic analysis: {e}")
            return vision_description

    def generate_report(
        self, 
        events: list[dict], 
        start_time: datetime | None = None, 
        end_time: datetime | None = None,
        stats: dict[str, int] | None = None,
        is_persisted: bool = False
    ) -> str:
        """
        Synthesize a final report using a Map-Reduce strategy to handle large context.
        """
        if not events:
            return "No events detected to report."

        # Format stats for the prompt
        stats_text = "No specific statistics provided."
        if stats:
            stats_text = "\n".join([f"- {label}: {count}" for label, count in stats.items()])

        # Include timeframe context if provided
        timeframe_str = ""
        if start_time and end_time:
            timeframe_str = f"Timeframe: {start_time.strftime('%Y-%m-%d %H:%M:%S')} to {end_time.strftime('%Y-%m-%d %H:%M:%S')}\n"

        # Chunk size: 20 events per LLM call (~1000-2000 tokens)
        chunk_size = 20
        event_chunks = [
            events[i : i + chunk_size] for i in range(0, len(events), chunk_size)
        ]

        if len(event_chunks) == 1:
            # If everything fits in one chunk, run the direct summary
            if is_persisted:
                events_text = self._format_persisted_events_to_text(events)
            else:
                events_text = self._format_events_to_text(events)
            
            try:
                prompt_input = {
                    "summaries": timeframe_str + events_text,
                    "stats_text": stats_text
                }
                logger.debug(f"Ollama Request (Analyst): {prompt_input}")
                response = self.summary_chain.invoke(prompt_input).strip()
                logger.info(f"Ollama Analyst Result:\n  Prompt Context: {timeframe_str}\n  Response: {response}")
                return response
            except Exception as e:
                return f"Error generating security report: {e}"

        # Otherwise, process chunks (The Map Step)
        logger.info(f"Summarizing {len(events)} events in {len(event_chunks)} chunks...")
        chunk_summaries = []
        for i, chunk in enumerate(event_chunks, 1):
            if is_persisted:
                events_text = self._format_persisted_events_to_text(chunk)
            else:
                events_text = self._format_events_to_text(chunk)
            
            try:
                logger.info(f"Processing summary chunk {i}/{len(event_chunks)}...")
                prompt_input = {"events_text": events_text}
                logger.debug(f"Ollama Request (Chunk {i}): {prompt_input}")
                summary = self.chunk_chain.invoke(prompt_input).strip()
                logger.info(f"Ollama Chunk {i} Result:\n  Response: {summary}")
                # No "Batch" markers here - we want the reducer to see a seamless stream of summaries
                chunk_summaries.append(summary)
            except Exception as e:
                logger.error(f"Error summarizing chunk {i}: {e}")

        # The Reduce Step
        logger.info("Synthesizing final report from chunk summaries...")
        combined_summaries = timeframe_str + "\n\n".join(chunk_summaries)
        try:
            prompt_input = {
                "summaries": combined_summaries,
                "stats_text": stats_text
            }
            logger.debug(f"Ollama Request (Reduce): {prompt_input}")
            response = self.summary_chain.invoke(prompt_input).strip()
            logger.info(f"Ollama Final Synthesis Result:\n  Response: {response}")
            return response
        except Exception as e:
            return f"Error synthesizing final security report: {e}"
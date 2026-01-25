from typing import List, Dict, Any
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from nvr_agent.config import OllamaConfig

class SecurityAnalyst:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.llm = Ollama(base_url=config.url, model=config.text_model)
        
        self.summary_template = PromptTemplate(
            input_variables=["events_json"],
            template="""
            You are a professional Security Analyst for a smart home. 
            Below is a JSON list of security events detected by cameras, enriched with Home Assistant sensor context.
            
            EVENTS:
            {events_json}
            
            YOUR TASK:
            1. Provide a concise, narrative summary of the day's activity.
            2. Extract key statistics (number of people, cars, etc.).
            3. Highlight interesting facts or potential security concerns (e.g., "A fox was seen", "The front door was opened right after a person arrived").
            4. Use a professional yet conversational tone.
            
            FORMAT:
            - **Summary**: (General overview)
            - **Statistics**: (Bullet points)
            - **Key Findings**: (Interesting observations)
            """
        )
        self.summary_chain = LLMChain(llm=self.llm, prompt=self.summary_template)

    def generate_report(self, events: List[Dict[str, Any]]) -> str:
        """
        Synthesize a final report from a list of enriched events.
        """
        import json
        events_json = json.dumps(events, indent=2)
        
        try:
            response = self.summary_chain.run(events_json=events_json)
            return response.strip()
        except Exception as e:
            return f"Error generating security report: {e}"

    def enrich_event_description(self, event: Dict[str, Any], context: Dict[str, Any]) -> str:
        """
        (Optional) Use the LLM to refine an individual event description using context.
        For now, we'll just aggregate context for the final report.
        """
        return event['description']

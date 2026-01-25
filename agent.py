import logging
from datetime import datetime, timedelta
from nvr_agent.config import load_config
from nvr_agent.frigate_client import FrigateClient
from nvr_agent.inference_engine import InferenceEngine
from nvr_agent.publisher import MqttPublisher
from nvr_agent.ha_client import HomeAssistantClient
from nvr_agent.analyst import SecurityAnalyst

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

def run_agent():
    # Load Config
    try:
        config = load_config()
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return

    # Initialize Components
    try:
        frigate = FrigateClient(config.frigate)
        inference = InferenceEngine(config.ollama)
        ha = HomeAssistantClient(config.home_assistant)
        analyst = SecurityAnalyst(config.ollama)
        publisher = MqttPublisher(config.mqtt)
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        return

    # Calculate time window
    now = datetime.now()
    cutoff_time = now - timedelta(hours=config.system.max_catchup_hours)
    timestamp = cutoff_time.timestamp()

    logger.info(f"Fetching events after {cutoff_time}...")
    events = frigate.get_events(limit=config.system.batch_limit, after=timestamp)
    logger.info(f"Found {len(events)} events.")

    enriched_events = []
    stats = {}

    for event in events:
        event_id = event.get("id")
        label = event.get("label", "unknown")
        camera = event.get("camera", "unknown")
        start_time_ts = event.get("start_time", 0)
        end_time_ts = event.get("end_time", start_time_ts + 30) # Default 30s window
        
        start_dt = datetime.fromtimestamp(start_time_ts)
        end_dt = datetime.fromtimestamp(end_time_ts)
        time_str = start_dt.strftime('%Y-%m-%d %H:%M:%S')

        logger.debug(f"Processing event {event_id} ({label} on {camera})...")
        
        # Get Snapshots (Multi-frame support)
        snapshots = []
        main_snapshot = frigate.get_snapshot(event_id)
        if main_snapshot:
            snapshots.append(main_snapshot)
        
        if not snapshots:
            logger.warning(f"Skipping {event_id}: No snapshot.")
            continue

        # Perception (Vision)
        prompt = f"Describe this {label} detected on {camera} camera. Focus on security relevant details like clothing, activity, or vehicle type."
        description = inference.analyze(snapshots, prompt)
        
        # Investigation (HA Context)
        # We look slightly before and after the event for context
        context_start = start_dt - timedelta(seconds=10)
        context_end = end_dt + timedelta(seconds=10)
        ha_context = ha.get_context(context_start, context_end)
        
        # Store enriched result
        enriched_event = {
            "time": time_str,
            "camera": camera,
            "label": label,
            "description": description,
            "ha_context": ha_context
        }
        enriched_events.append(enriched_event)
        
        # Update simple stats for MQTT state
        stats[label] = stats.get(label, 0) + 1

    # Reporting (Synthesis)
    logger.info("Generating Daily Security Report...")
    report = analyst.generate_report(enriched_events)

    # Publish to MQTT
    logger.info("Publishing to Home Assistant via MQTT...")
    publisher.publish(
        state=f"Processed {len(enriched_events)} events",
        attributes={
            "total_events_scanned": len(enriched_events),
            "statistics": stats,
            "daily_report": report,
            "last_updated": datetime.now().isoformat()
        }
    )
    logger.info("Done.")

if __name__ == "__main__":
    run_agent()

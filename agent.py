import time
from datetime import datetime, timedelta
from nvr_agent.config import load_config
from nvr_agent.frigate_client import FrigateClient
from nvr_agent.inference_engine import InferenceEngine
from nvr_agent.publisher import HomeAssistantPublisher

def run_agent():
    # Load Config
    try:
        config = load_config()
    except Exception as e:
        print(f"Failed to load config: {e}")
        return

    # Initialize Components
    frigate = FrigateClient(config.frigate)
    inference = InferenceEngine(config.ollama)
    publisher = HomeAssistantPublisher(config.home_assistant)

    # Calculate time window
    cutoff_time = datetime.now() - timedelta(hours=config.system.max_catchup_hours)
    timestamp = cutoff_time.timestamp()

    print(f"Fetching events after {cutoff_time}...")
    events = frigate.get_events(limit=config.system.batch_limit, after=timestamp)
    print(f"Found {len(events)} events.")

    analyzed_events = []
    stats = {}

    for event in events:
        event_id = event.get("id")
        label = event.get("label", "unknown")
        camera = event.get("camera", "unknown")
        start_time = event.get("start_time", 0)
        
        # Format time
        time_str = datetime.fromtimestamp(start_time).strftime('%Y-%m-%d %H:%M:%S')

        print(f"Processing event {event_id} ({label} on {camera})...")
        
        # Get Snapshot
        snapshot = frigate.get_snapshot(event_id)
        if not snapshot:
            print(f"Skipping {event_id}: No snapshot.")
            continue

        # Analyze
        prompt = f"Describe this {label} detected on {camera} camera. Focus on security relevant details like clothing, activity, or vehicle type."
        description = inference.analyze(snapshot, prompt)
        
        # Store result
        analyzed_events.append({
            "time": time_str,
            "camera": camera,
            "description": description,
            "label": label
        })
        
        # Update Stats
        stats[label] = stats.get(label, 0) + 1

    # Publish to HA
    print("Publishing to Home Assistant...")
    publisher.publish(
        state=f"Processed {len(analyzed_events)} events",
        attributes={
            "total_events_scanned": len(analyzed_events),
            "statistics": stats,
            "events": analyzed_events,
            "last_updated": datetime.now().isoformat()
        }
    )
    print("Done.")

if __name__ == "__main__":
    run_agent()

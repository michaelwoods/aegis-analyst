import logging
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from aegis_analyst.analyst import SecurityAnalyst
from aegis_analyst.config import load_config
from aegis_analyst.frigate_client import FrigateClient
from aegis_analyst.ha_client import HomeAssistantClient
from aegis_analyst.inference_engine import InferenceEngine
from aegis_analyst.models import EnrichedEvent
from aegis_analyst.persistence import PersistenceManager
from aegis_analyst.publisher import MqttPublisher

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def process_event(i, total_found, event, config, frigate, inference, ha, analyst, persistence, enriched_events, global_stats, camera_stats, lock):
    """Worker function to process a single event."""
    if persistence.is_event_processed(event.id):
        logger.info(f"Skipping already processed event {event.id}")
        return

    start_time_ts = event.start_time
    # Use end_time if available, otherwise assume 30s duration
    end_time_ts = event.end_time if event.end_time else start_time_ts + 30

    start_dt = datetime.fromtimestamp(start_time_ts)
    end_dt = datetime.fromtimestamp(end_time_ts)
    time_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")

    logger.info(
        f"[{i}/{total_found}] Processing event {event.id} "
        f"({event.label} on {event.camera})..."
    )

    # Tier 1: Perception (Vision)
    # Check if Frigate already has a Generative AI description
    vision_description = event.frigate_description or event.sub_label
    if vision_description:
        logger.info(f"Using existing vision description from Frigate for {event.id}")
    else:
        # Fallback Perception - No existing description, we must generate one
        # Get Snapshots (Multi-frame support)
        snapshots = []

        # 1. Try dedicated snapshot (Primary Evidence)
        if not event.has_snapshot:
            logger.info(f"Event {event.id} metadata indicates no snapshot saved.")

        main_snapshot = frigate.get_snapshot(event.id)
        if main_snapshot:
            logger.info(f"Acquired primary snapshot from Frigate for event {event.id}")
            snapshots.append(main_snapshot)

        # 2. Multi-frame fetching from recording
        target_frames = config.system.frames_per_event
        if not snapshots and target_frames < 1:
            target_frames = 1

        if len(snapshots) < target_frames:
            needed = target_frames - len(snapshots)
            logger.info(f"Attempting to extract {needed} additional frame(s) from recordings for event {event.id}")
            # Calculate timestamps distributed across the event duration
            duration = (end_time_ts - start_time_ts)
            interval = duration / (needed + 1)

            for f in range(1, needed + 1):
                ts = start_time_ts + (interval * f)
                frame = frigate.get_frame_from_recording(event.camera, ts)
                if frame:
                    logger.info(f"Acquired frame from recording at {ts} for event {event.id}")
                    snapshots.append(frame)

        # 3. Last Resort: Try thumbnail
        if not snapshots:
            logger.info(f"No snapshots or recording frames found for event {event.id}. Trying thumbnail...")
            thumb = frigate.get_thumbnails(event.id)
            if thumb:
                logger.info(f"Acquired thumbnail for event {event.id}")
                snapshots.append(thumb)

        if snapshots:
            logger.info(f"Total images acquired for event {event.id}: {len(snapshots)}")
        else:
            logger.warning(f"Skipping {event.id}: No visual data found.")
            return

        # Perception (Vision) - This part hits the GPU
        prompt = f"Describe this {event.label} detected on {event.camera} camera. Focus on security relevant details like clothing, activity, or vehicle type."
        vision_description = inference.analyze(snapshots, prompt)

    # Investigation (HA Context)
    context_start = start_dt - timedelta(seconds=10)
    context_end = end_dt + timedelta(seconds=10)
    ha_context = ha.get_context(context_start, context_end)

    # Tier 2: Semantic Analysis (Investigation)
    # Correlate vision description with HA context
    final_narrative = analyst.analyze_event(vision_description, ha_context)

    # 4. Optional: Write back to Frigate
    if config.frigate.write_back_enabled:
        if config.frigate.write_back_target == "description":
            frigate.set_description(event.id, final_narrative)
        else:
            # Default to sub_label - use a short summary for UI
            short_summary = analyst.summarize_description(final_narrative)
            
            # Promotion logic: Add ALERT prefix for interesting labels
            if event.label in ["person", "car"]:
                short_summary = f"ALERT: {short_summary}"
            
            frigate.set_sub_label(event.id, event.camera, short_summary)

    # Thread-safe updates
    with lock:
        enriched_event = EnrichedEvent(
            event=event, description=final_narrative, context=ha_context, time_str=time_str
        )
        enriched_events.append(enriched_event)
        
        # Record as processed
        persistence.mark_event_processed(
            event_id=event.id,
            camera=event.camera,
            label=event.label,
            timestamp=event.start_time,
            description=final_narrative
        )

        # Update Global Stats
        global_stats[event.label] = global_stats.get(event.label, 0) + 1
        
        # Update Camera Stats
        if event.camera not in camera_stats:
            camera_stats[event.camera] = {}
        cam_map = camera_stats[event.camera]
        cam_map[event.label] = cam_map.get(event.label, 0) + 1


def run_iteration(config, frigate, inference, ha, analyst, persistence, publisher):
    # Calculate time window
    now = datetime.now()
    cutoff_time = now - timedelta(hours=config.system.max_catchup_hours)
    timestamp = cutoff_time.timestamp()

    logger.info(f"Fetching events after {cutoff_time}...")
    events = frigate.get_events(limit=config.system.batch_limit, after=timestamp)
    logger.info(f"Found {len(events)} events.")

    if not events:
        logger.info("No new events to process.")
        return

    enriched_events = []
    global_stats = {}
    camera_stats = {}
    total_found = len(events)
    lock = threading.Lock()

    # Parallelize event processing
    max_workers = config.system.max_concurrent_tasks
    logger.info(f"Processing events with {max_workers} concurrent workers...")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for i, event in enumerate(events, 1):
            executor.submit(
                process_event, i, total_found, event, config, 
                frigate, inference, ha, analyst, persistence, enriched_events, global_stats, camera_stats, lock
            )

    # Reporting (Synthesis)
    logger.info("Generating Daily Security Report...")
    
    # Use the DB to get ALL events in the window for the report, 
    # not just the ones processed in this iteration.
    recent_events = persistence.get_recent_descriptions(after=timestamp, limit=500)
    db_stats = persistence.get_stats(after=timestamp)
    
    report = analyst.generate_report(
        recent_events,
        start_time=cutoff_time,
        end_time=now,
        stats=db_stats["global"],
        is_persisted=True
    )

    # Publish to MQTT
    logger.info("Publishing to Home Assistant via MQTT...")
    publisher.publish_run(
        report=report, 
        global_stats=db_stats["global"], 
        camera_stats=db_stats["camera"],
        total_events=len(recent_events)
    )
    logger.info("Done.")


def run_agent():
    # Load Config
    try:
        config = load_config()
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return

    # Initialize Components
    try:
        persistence = PersistenceManager()
        frigate = FrigateClient(config.frigate)
        inference = InferenceEngine(config.ollama)
        ha = HomeAssistantClient(config.home_assistant)
        analyst = SecurityAnalyst(config.ollama)
        publisher = MqttPublisher(config.mqtt, persistence)
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        return

    logger.info(
        f"Agent started. Polling interval: {config.system.polling_interval_minutes} minutes."
    )

    while True:
        try:
            run_iteration(config, frigate, inference, ha, analyst, persistence, publisher)
        except Exception as e:
            logger.error(f"Error during iteration: {e}")

        logger.info(f"Sleeping for {config.system.polling_interval_minutes} minutes...")
        time.sleep(config.system.polling_interval_minutes * 60)


if __name__ == "__main__":
    run_agent()
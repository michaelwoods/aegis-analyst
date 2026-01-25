import logging
import time
from datetime import datetime, timedelta

from aegis_analyst.analyst import SecurityAnalyst
from aegis_analyst.config import load_config
from aegis_analyst.frigate_client import FrigateClient
from aegis_analyst.ha_client import HomeAssistantClient
from aegis_analyst.inference_engine import InferenceEngine
from aegis_analyst.models import EnrichedEvent
from aegis_analyst.publisher import MqttPublisher

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_iteration(config, frigate, inference, ha, analyst, publisher):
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
    stats = {}
    total_found = len(events)

    for i, event in enumerate(events, 1):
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

        # 0. Check if Frigate already has a Generative AI description
        description = event.frigate_description or event.sub_label
        if description:
            logger.info(f"Using existing description from Frigate for {event.id}")
        else:
            # Perception (Vision) - No existing description, we must generate one
            # Get Snapshots (Multi-frame support)
            # We attempt to retrieve visual evidence in order of quality/reliability:
            # 1. Dedicated Event Snapshot (Best quality, if enabled in Frigate)
            # 2. Recording Frames (High quality, extracted from 24/7 video)
            # 3. Thumbnail (Low quality/resolution, fallback)
            snapshots = []

            # 1. Try dedicated snapshot (Primary Evidence)
            if not event.has_snapshot:
                logger.info(f"Event {event.id} metadata indicates no snapshot saved.")

            main_snapshot = frigate.get_snapshot(event.id)
            if main_snapshot:
                snapshots.append(main_snapshot)

            # 2. Multi-frame fetching from recording
            # If the user requested more than 1 frame, or if snapshot failed
            target_frames = config.system.frames_per_event

            # If we have no snapshots yet, we need at least 1 from the recording
            if not snapshots and target_frames < 1:
                target_frames = 1

            if len(snapshots) < target_frames:
                needed = target_frames - len(snapshots)
                logger.info(
                    f"Attempting to extract {needed} additional frame(s) from video for {event.id}..."
                )

                # Calculate timestamps distributed across the event duration
                duration = (
                    event.end_time or (event.start_time + 30)
                ) - event.start_time
                interval = duration / (needed + 1)

                for f in range(1, needed + 1):
                    ts = event.start_time + (interval * f)
                    frame = frigate.get_frame_from_recording(event.camera, ts)
                    if frame:
                        snapshots.append(frame)

            # 3. Last Resort: Try thumbnail if we STILL have nothing
            if not snapshots:
                logger.info(
                    f"No snapshots or recording frames found for {event.id}, attempting thumbnail fallback..."
                )
                thumb = frigate.get_thumbnails(event.id)
                if thumb:
                    snapshots.append(thumb)

            if snapshots:
                logger.info(
                    f"Successfully acquired {len(snapshots)} image(s) for {event.id}"
                )

            if not snapshots:
                logger.warning(
                    f"Skipping {event.id}: No visual data found (checked snapshot, recording, and thumbnail)."
                )
                continue

            # Perception (Vision)
            prompt = f"Describe this {event.label} detected on {event.camera} camera. Focus on security relevant details like clothing, activity, or vehicle type."
            description = inference.analyze(snapshots, prompt)

        # Investigation (HA Context)
        # We look slightly before and after the event for context
        context_start = start_dt - timedelta(seconds=10)
        context_end = end_dt + timedelta(seconds=10)
        ha_context = ha.get_context(context_start, context_end)

        # Store enriched result using Pydantic Model
        enriched_event = EnrichedEvent(
            event=event, description=description, context=ha_context, time_str=time_str
        )
        enriched_events.append(enriched_event)

        # Update simple stats for MQTT state
        stats[event.label] = stats.get(event.label, 0) + 1

    # Reporting (Synthesis)
    logger.info("Generating Daily Security Report...")
    # Analyst expects a list of dicts for the prompt, so we dump the models
    report = analyst.generate_report([e.model_dump() for e in enriched_events])

    # Publish to MQTT
    logger.info("Publishing to Home Assistant via MQTT...")
    publisher.publish_run(report=report, stats=stats, total_events=len(enriched_events))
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
        frigate = FrigateClient(config.frigate)
        inference = InferenceEngine(config.ollama)
        ha = HomeAssistantClient(config.home_assistant)
        analyst = SecurityAnalyst(config.ollama)
        publisher = MqttPublisher(config.mqtt)
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        return

    logger.info(
        f"Agent started. Polling interval: {config.system.polling_interval_minutes} minutes."
    )

    while True:
        try:
            run_iteration(config, frigate, inference, ha, analyst, publisher)
        except Exception as e:
            logger.error(f"Error during iteration: {e}")

        logger.info(f"Sleeping for {config.system.polling_interval_minutes} minutes...")
        time.sleep(config.system.polling_interval_minutes * 60)


if __name__ == "__main__":
    run_agent()
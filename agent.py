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
from aegis_analyst.persistence import PersistenceManager
from aegis_analyst.publisher import MqttPublisher
from aegis_analyst.utils import create_animated_gif

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def process_review(i, total_found, review, config, frigate, inference, ha, analyst, persistence, publisher, enriched_reviews, global_stats, camera_stats, lock):
    """Worker function to process a single review item."""
    review_id = review.get("id")
    if persistence.is_review_processed(review_id):
        logger.info(f"Skipping already processed review {review_id}")
        return

    start_time_ts = review.get("start_time", 0)
    end_time_ts = review.get("end_time", start_time_ts + 30)
    camera = review.get("camera", "unknown")
    severity = review.get("severity", "detection")

    start_dt = datetime.fromtimestamp(start_time_ts)
    end_dt = datetime.fromtimestamp(end_time_ts)

    logger.info(
        f"[{i}/{total_found}] Processing review {review_id} "
        f"({severity} on {camera})..."
    )

    # Tier 1: Perception (Vision)
    # Check if review already has a description (from Frigate GenAI)
    # The review item might have multiple detections, but we look for a top-level description
    vision_description = review.get("data", {}).get("description")
    
    if not vision_description:
        # Fallback Perception - No existing description, we must generate one
        snapshot = frigate.get_review_snapshot(review_id)
        
        # Robust Fallback: If review snapshot is missing, try fetching from recordings
        if not snapshot:
            logger.info(f"Review snapshot missing for {review_id}, attempting to fetch frame from recording...")
            snapshot = frigate.get_frame_from_recording(camera, start_time_ts)

        if snapshot:
            # Simple prompt for the VLM
            labels = review.get("data", {}).get("objects", [])
            label_str = ", ".join(labels) if labels else "activity"
            prompt = f"Describe this {label_str} detected on {camera} camera. Focus on security relevant details."
            vision_description = inference.analyze([snapshot], prompt)
        else:
            logger.warning(f"Skipping review {review_id}: No visual data found in review item or recordings.")
            return

    # Investigation (HA Context)
    context_start = start_dt - timedelta(seconds=10)
    context_end = end_dt + timedelta(seconds=10)
    ha_context = ha.get_context(context_start, context_end)

    # Tier 2: Semantic Analysis (Investigation)
    # Correlate vision description with HA context
    try:
        final_narrative = analyst.analyze_event(vision_description, ha_context)
    except Exception as e:
        logger.error(f"Failed semantic analysis for review {review_id}: {e}")
        final_narrative = vision_description

    # 4. Optional: Write back to Frigate
    if config.frigate.write_back_enabled:
        try:
            # For reviews, we typically set description as sub_label isn't standard for review items via API yet,
            # but Frigate UI uses 'description' for GenAI results.
            frigate.set_description(review_id, final_narrative)
        except Exception as e:
            logger.error(f"Failed write-back for review {review_id}: {e}")

    # 5. Highlight Camera (Visual Feedback)
    # We only publish highlights for high severity items (alert) to save bandwidth
    if severity == "alert":
        try:
            # First Choice: Use Frigate's native Preview WebP (Fast, high quality scrubber)
            preview_bytes = frigate.get_review_preview(review_id)
            if preview_bytes:
                publisher.publish_highlight(preview_bytes)
            else:
                # Fallback: Manually create an animated GIF from 3 frames
                logger.info(f"Native preview missing for {review_id}, generating custom GIF fallback...")
                mid_ts = (start_time_ts + end_time_ts) / 2
                frames = []
                for ts in [start_time_ts, mid_ts, end_time_ts]:
                    f = frigate.get_frame_from_recording(camera, ts)
                    if f:
                        frames.append(f)
                
                if frames:
                    gif_data = create_animated_gif(frames)
                    publisher.publish_highlight(gif_data)
        except Exception as e:
            logger.error(f"Failed to generate highlight visual for {review_id}: {e}")

    # Thread-safe updates
    with lock:
        try:
            # Record as processed
            persistence.mark_review_processed(
                review_id=review_id,
                camera=camera,
                severity=severity,
                timestamp=start_time_ts,
                description=final_narrative
            )

            # Update Global Stats (using severity)
            global_stats[severity] = global_stats.get(severity, 0) + 1
            
            # Update Camera Stats
            if camera not in camera_stats:
                camera_stats[camera] = {}
            cam_map = camera_stats[camera]
            cam_map[severity] = cam_map.get(severity, 0) + 1
        except Exception as e:
            logger.error(f"Failed to record state for review {review_id}: {e}")


def run_iteration(config, frigate, inference, ha, analyst, persistence, publisher):
    # Calculate time window
    now = datetime.now()
    cutoff_time = now - timedelta(hours=config.system.max_catchup_hours)
    timestamp = cutoff_time.timestamp()

    logger.info(f"Fetching reviews after {cutoff_time}...")
    reviews = frigate.get_reviews(limit=config.system.batch_limit, after=timestamp)
    logger.info(f"Found {len(reviews)} reviews.")

    if not reviews:
        logger.info("No new reviews to process.")
        return

    enriched_reviews = []
    global_stats = {}
    camera_stats = {}
    total_found = len(reviews)
    lock = threading.Lock()

    # Parallelize review processing
    max_workers = config.system.max_concurrent_tasks
    logger.info(f"Processing reviews with {max_workers} concurrent workers...")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for i, review in enumerate(reviews, 1):
            executor.submit(
                process_review, i, total_found, review, config, 
                frigate, inference, ha, analyst, persistence, publisher, enriched_reviews, global_stats, camera_stats, lock
            )

    # Reporting (Synthesis)
    logger.info("Generating Daily Security Report...")
    
    # Use the DB to get ALL items in the window for the report
    recent_items = persistence.get_recent_descriptions(after=timestamp, limit=500)
    db_stats = persistence.get_stats(after=timestamp)
    
    report = "Report generation failed."
    try:
        report = analyst.generate_report(
            recent_items,
            start_time=cutoff_time,
            end_time=now,
            stats=db_stats["global"],
            is_persisted=True
        )
    except Exception as e:
        logger.error(f"Critical error during report synthesis: {e}")

    # Publish to MQTT
    logger.info("Publishing to Home Assistant via MQTT...")
    try:
        publisher.publish_run(
            report=report, 
            global_stats=db_stats["global"], 
            camera_stats=db_stats["camera"],
            total_events=len(recent_items)
        )
    except Exception as e:
        logger.error(f"Failed to publish to MQTT: {e}")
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
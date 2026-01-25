import sqlite3
import logging
import json
from datetime import datetime
from typing import Set, Optional, Dict, Any

logger = logging.getLogger(__name__)

class PersistenceManager:
    def __init__(self, db_path: str = "data/aegis_analyst.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database schema."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # Table for tracking processed Frigate events
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS processed_events (
                        event_id TEXT PRIMARY KEY,
                        camera TEXT,
                        label TEXT,
                        timestamp REAL,
                        ai_description TEXT,
                        processed_at REAL
                    )
                """)
                # Table for persistent MQTT discovery keys
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mqtt_discovery (
                        object_id TEXT PRIMARY KEY
                    )
                """)
                conn.commit()
                logger.info(f"Persistence database initialized at {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise

    # --- Event Persistence ---

    def is_event_processed(self, event_id: str) -> bool:
        """Check if an event has already been processed."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM processed_events WHERE event_id = ?", (event_id,))
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"Error checking event status: {e}")
            return False

    def mark_event_processed(self, event_id: str, camera: str, label: str, timestamp: float, description: str):
        """Record a processed event."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO processed_events 
                    (event_id, camera, label, timestamp, ai_description, processed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (event_id, camera, label, timestamp, description, datetime.now().timestamp()))
                conn.commit()
        except Exception as e:
            logger.error(f"Error marking event as processed: {e}")

    def get_recent_descriptions(
        self, 
        after: Optional[float] = None, 
        before: Optional[float] = None, 
        limit: int = 100
    ) -> list[Dict[str, Any]]:
        """Retrieve recent AI descriptions for reporting."""
        try:
            query = "SELECT event_id, camera, label, timestamp, ai_description FROM processed_events"
            params = []
            conditions = []
            
            if after:
                conditions.append("timestamp >= ?")
                params.append(after)
            if before:
                conditions.append("timestamp <= ?")
                params.append(before)
                
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
                
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error retrieving recent descriptions: {e}")
            return []

    def get_stats(self, after: Optional[float] = None) -> Dict[str, Any]:
        """
        Get aggregated statistics from the database.
        Returns a dict with 'global' and 'camera' keys.
        """
        stats = {"global": {}, "camera": {}}
        try:
            query = "SELECT camera, label, COUNT(*) as count FROM processed_events"
            params = []
            if after:
                query += " WHERE timestamp >= ?"
                params.append(after)
            query += " GROUP BY camera, label"
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                for camera, label, count in rows:
                    # Global
                    stats["global"][label] = stats["global"].get(label, 0) + count
                    # Per Camera
                    if camera not in stats["camera"]:
                        stats["camera"][camera] = {}
                    stats["camera"][camera][label] = count
                    
            return stats
        except Exception as e:
            logger.error(f"Error retrieving stats from DB: {e}")
            return stats

    # --- MQTT Discovery Persistence ---

    def get_discovery_keys(self) -> Set[str]:
        """Load all discovered MQTT object IDs."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT object_id FROM mqtt_discovery")
                return {row[0] for row in cursor.fetchall()}
        except Exception as e:
            logger.error(f"Error loading discovery keys: {e}")
            return set()

    def add_discovery_key(self, object_id: str):
        """Persist a new discovery key."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT OR IGNORE INTO mqtt_discovery (object_id) VALUES (?)", (object_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error adding discovery key: {e}")

    def remove_discovery_key(self, object_id: str):
        """Remove a discovery key from persistence."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM mqtt_discovery WHERE object_id = ?", (object_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error removing discovery key: {e}")

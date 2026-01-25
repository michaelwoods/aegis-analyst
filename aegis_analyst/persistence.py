import sqlite3
import logging
from datetime import datetime
from typing import Set, Optional, Dict, Any, Generator
from contextlib import contextmanager

logger = logging.getLogger(__name__)

class PersistenceManager:
    def __init__(self, db_path: str = "data/aegis_analyst.db"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for database connections with WAL mode enabled."""
        conn = sqlite3.connect(self.db_path, timeout=30)
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            yield conn
        finally:
            conn.close()

    def _init_db(self):
        """Initialize the database schema."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Table for tracking processed Frigate review items
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS processed_reviews (
                        review_id TEXT PRIMARY KEY,
                        camera TEXT,
                        severity TEXT,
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

    # --- Review Persistence ---

    def is_review_processed(self, review_id: str) -> bool:
        """Check if a review item has already been processed."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM processed_reviews WHERE review_id = ?", (review_id,))
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"Error checking review status: {e}")
            return False

    def mark_review_processed(self, review_id: str, camera: str, severity: str, timestamp: float, description: str):
        """Record a processed review item."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO processed_reviews 
                    (review_id, camera, severity, timestamp, ai_description, processed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (review_id, camera, severity, timestamp, description, datetime.now().timestamp()))
                conn.commit()
        except Exception as e:
            logger.error(f"Error marking review as processed: {e}")

    def get_recent_descriptions(
        self, 
        after: Optional[float] = None, 
        before: Optional[float] = None, 
        limit: int = 100
    ) -> list[Dict[str, Any]]:
        """Retrieve recent AI descriptions for reporting."""
        try:
            query = "SELECT review_id, camera, severity, timestamp, ai_description FROM processed_reviews"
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
            
            with self._get_connection() as conn:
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
        stats: Dict[str, Any] = {"global": {}, "camera": {}}
        try:
            query = "SELECT camera, severity, COUNT(*) as count FROM processed_reviews"
            params = []
            if after:
                query += " WHERE timestamp >= ?"
                params.append(after)
            query += " GROUP BY camera, severity"
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                for camera, severity, count in rows:
                    # Global
                    stats["global"][severity] = stats["global"].get(severity, 0) + count
                    # Per Camera
                    if camera not in stats["camera"]:
                        stats["camera"][camera] = {}
                    stats["camera"][camera][severity] = count
                    
            return stats
        except Exception as e:
            logger.error(f"Error retrieving stats from DB: {e}")
            return stats

    # --- MQTT Discovery Persistence ---

    def get_discovery_keys(self) -> Set[str]:
        """Load all discovered MQTT object IDs."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT object_id FROM mqtt_discovery")
                return {row[0] for row in cursor.fetchall()}
        except Exception as e:
            logger.error(f"Error loading discovery keys: {e}")
            return set()

    def add_discovery_key(self, object_id: str):
        """Persist a new discovery key."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT OR IGNORE INTO mqtt_discovery (object_id) VALUES (?)", (object_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error adding discovery key: {e}")

    def remove_discovery_key(self, object_id: str):
        """Remove a discovery key from persistence."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM mqtt_discovery WHERE object_id = ?", (object_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error removing discovery key: {e}")

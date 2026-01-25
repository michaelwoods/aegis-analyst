import unittest
import os
import sqlite3
from aegis_analyst.persistence import PersistenceManager

class TestPersistenceManager(unittest.TestCase):
    def setUp(self):
        self.db_path = "tests/test_aegis.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.pm = PersistenceManager(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_event_processing(self):
        event_id = "test_evt"
        self.assertFalse(self.pm.is_event_processed(event_id))
        
        self.pm.mark_event_processed(event_id, "cam", "person", 123456.0, "desc")
        self.assertTrue(self.pm.is_event_processed(event_id))
        
        recent = self.pm.get_recent_descriptions()
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["event_id"], event_id)
        self.assertEqual(recent[0]["ai_description"], "desc")

    def test_get_recent_descriptions_filtering(self):
        self.pm.mark_event_processed("old", "cam", "person", 100.0, "old desc")
        self.pm.mark_event_processed("new", "cam", "person", 200.0, "new desc")
        
        recent = self.pm.get_recent_descriptions(after=150.0)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["event_id"], "new")
        
        recent = self.pm.get_recent_descriptions(before=150.0)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["event_id"], "old")

    def test_get_stats(self):
        self.pm.mark_event_processed("evt1", "cam1", "person", 100.0, "desc")
        self.pm.mark_event_processed("evt2", "cam1", "person", 110.0, "desc")
        self.pm.mark_event_processed("evt3", "cam2", "car", 120.0, "desc")
        
        stats = self.pm.get_stats()
        self.assertEqual(stats["global"]["person"], 2)
        self.assertEqual(stats["global"]["car"], 1)
        self.assertEqual(stats["camera"]["cam1"]["person"], 2)
        self.assertEqual(stats["camera"]["cam2"]["car"], 1)
        
        # Test with 'after'
        stats = self.pm.get_stats(after=115.0)
        self.assertEqual(stats["global"].get("person", 0), 0)
        self.assertEqual(stats["global"]["car"], 1)

    def test_discovery_keys(self):
        key = "sensor.test"
        keys = self.pm.get_discovery_keys()
        self.assertNotIn(key, keys)
        
        self.pm.add_discovery_key(key)
        keys = self.pm.get_discovery_keys()
        self.assertIn(key, keys)
        
        self.pm.remove_discovery_key(key)
        keys = self.pm.get_discovery_keys()
        self.assertNotIn(key, keys)

if __name__ == '__main__':
    unittest.main()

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

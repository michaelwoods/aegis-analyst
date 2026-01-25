import unittest
import os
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

    def test_review_processing(self):
        review_id = "test_rev"
        self.assertFalse(self.pm.is_review_processed(review_id))
        
        self.pm.mark_review_processed(review_id, "cam", "alert", 123456.0, "desc")
        self.assertTrue(self.pm.is_review_processed(review_id))
        
        recent = self.pm.get_recent_descriptions()
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["review_id"], review_id)
        self.assertEqual(recent[0]["ai_description"], "desc")

    def test_get_recent_descriptions_filtering(self):
        self.pm.mark_review_processed("old", "cam", "detection", 100.0, "old desc")
        self.pm.mark_review_processed("new", "cam", "detection", 200.0, "new desc")
        
        recent = self.pm.get_recent_descriptions(after=150.0)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["review_id"], "new")
        
        recent = self.pm.get_recent_descriptions(before=150.0)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["review_id"], "old")

    def test_get_stats(self):
        self.pm.mark_review_processed("rev1", "cam1", "alert", 100.0, "desc")
        self.pm.mark_review_processed("rev2", "cam1", "alert", 110.0, "desc")
        self.pm.mark_review_processed("rev3", "cam2", "detection", 120.0, "desc")
        
        stats = self.pm.get_stats()
        self.assertEqual(stats["global"]["alert"], 2)
        self.assertEqual(stats["global"]["detection"], 1)
        self.assertEqual(stats["camera"]["cam1"]["alert"], 2)
        self.assertEqual(stats["camera"]["cam2"]["detection"], 1)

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
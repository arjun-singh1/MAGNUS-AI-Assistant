import unittest
import tempfile
from pathlib import Path
from memory.storage import MemoryStorage
from memory.memory import remember_preference, recall_memory, list_memories, delete_memory, clear_memories

class TestMemory(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage_file = Path(self.temp_dir.name) / "test_memories.json"
        self.storage = MemoryStorage(storage_path=self.storage_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_memory_storage_crud(self):
        # Set
        self.storage.set("main_project", "Market Data Engine", "project")
        
        # Get
        val = self.storage.get("main_project")
        self.assertEqual(val, "Market Data Engine")

        # List
        all_mem = self.storage.list_all()
        self.assertIn("main_project", all_mem)

        # Delete
        self.assertTrue(self.storage.delete("main_project"))
        self.assertIsNone(self.storage.get("main_project"))

    def test_memory_toggle(self):
        self.storage.set_enabled(False)
        self.storage.set("key", "val")
        self.assertIsNone(self.storage.get("key"))

if __name__ == "__main__":
    unittest.main()

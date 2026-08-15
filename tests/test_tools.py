import unittest
import os
import tempfile
from pathlib import Path
from tools.registry import ToolRegistry, registry
from tools.filesystem.files import create_file, read_file, list_files, search_files, create_directory, delete_file, move_file
from tools.computer.mouse import get_cursor_position
from tools.computer.screen import get_screen_size
from tools.terminal.terminal import execute_command

class TestTools(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registry_lookup_and_definitions(self):
        defs = registry.get_all_definitions()
        self.assertGreater(len(defs), 5)
        names = [d.name for d in defs]
        self.assertIn("open_application", names)
        self.assertIn("take_screenshot", names)
        self.assertIn("list_files", names)
        self.assertIn("search_web", names)

    def test_filesystem_operations(self):
        file_a = str(self.test_path / "sample.txt")
        
        # 1. Create file
        create_res = create_file(file_a, "Hello Magnus World")
        self.assertEqual(create_res["status"], "success")
        
        # 2. Read file
        read_res = read_file(file_a)
        self.assertEqual(read_res["status"], "success")
        self.assertEqual(read_res["content"], "Hello Magnus World")

        # 3. List files
        list_res = list_files(str(self.test_path))
        self.assertEqual(list_res["status"], "success")
        self.assertEqual(list_res["total_found"], 1)

        # 4. Search files
        search_res = search_files("sample", directory_path=str(self.test_path))
        self.assertEqual(search_res["status"], "success")
        self.assertEqual(search_res["results_count"], 1)

        # 5. Delete file
        del_res = delete_file(file_a)
        self.assertEqual(del_res["status"], "success")
        self.assertFalse(os.path.exists(file_a))

    def test_terminal_command(self):
        res = execute_command("echo test_magnus_execution", cwd=str(self.test_path))
        self.assertEqual(res["status"], "success")
        self.assertIn("test_magnus_execution", res["stdout"])

    def test_screen_and_mouse(self):
        metrics = get_screen_size()
        self.assertEqual(metrics["status"], "success")
        self.assertGreater(metrics["width"], 0)
        self.assertGreater(metrics["height"], 0)

        pos = get_cursor_position()
        self.assertIsInstance(pos, tuple)
        self.assertEqual(len(pos), 2)

if __name__ == "__main__":
    unittest.main()

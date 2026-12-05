import tempfile
import unittest
from datetime import datetime
from pathlib import Path


from file_indexer.scanner import FileScanner


class TestFileIndexer(unittest.TestCase):

    def test_scan_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            (directory / "test.txt").touch()
            (directory / "example.pdf").touch()

            fs = FileScanner()

            results = fs.scan_directory(temp_dir)
            self.assertEqual(len(results), 2)

    def test_scan_nested_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            sub_directory = directory / "subfolder"
            sub_directory.mkdir()

            (sub_directory / "nested.md").touch()

            fs = FileScanner()

            results = fs.scan_directory(temp_dir)
            self.assertEqual(len(results), 1)

    def test_scan_correct_name(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            test = (directory / "test.txt")

            test.touch()

            fs = FileScanner()

            result = fs.get_metadata(test)
            self.assertEqual(result.name, "test.txt")

    def test_scan_correct_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            test = (directory / "test.txt")

            test.touch()

            fs = FileScanner()

            result = fs.get_metadata(test)

            self.assertEqual(result.extension, ".txt")

    def test_scan_correct_file_size(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            test = directory / "test.txt"
            test.write_text("Hello")

            fs = FileScanner()

            result = fs.get_metadata(test)

            self.assertEqual(result.size, 5)

    def test_scan_correct_modified_date(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            test = directory / "test.txt"
            test.touch()

            fs = FileScanner()

            result = fs.get_metadata(test)

            self.assertEqual(result.modified_date, datetime.fromtimestamp(test.stat().st_mtime))

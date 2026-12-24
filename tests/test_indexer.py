import tempfile
import unittest
import io
from datetime import datetime
from pathlib import Path
from contextlib import redirect_stderr
from unittest.mock import patch
from file_indexer.scanner import FileScanner


class TestFileIndexer(unittest.TestCase):

    def test_scan_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            (directory / "test.txt").touch()
            (directory / "example.pdf").touch()

            fs = FileScanner()

            results, _, _, _, _ = fs.scan_directory(temp_dir)
            self.assertEqual(len(results), 2)

    def test_scan_nested_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            sub_directory = directory / "subfolder"
            sub_directory.mkdir()

            (sub_directory / "nested.md").touch()

            fs = FileScanner()

            results, _, _, _, _ = fs.scan_directory(temp_dir)
            self.assertEqual(len(results), 1)

    def test_scan_correct_name(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            test = directory / "test.txt"

            test.touch()

            fs = FileScanner()

            result = fs.get_metadata(test)
            self.assertEqual(result.name, "test.txt")

    def test_scan_correct_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            test = directory / "test.txt"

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

            self.assertEqual(
                result.modified_date, datetime.fromtimestamp(test.stat().st_mtime)
            )

    def test_handle_walk_error(self):
        fs = FileScanner()
        error_output = io.StringIO()
        error = OSError("Permission denied")

        def fake_walk(path, on_error=None):
            on_error(error)
            return iter([])

        with patch.object(Path, "walk", fake_walk):
            with redirect_stderr(error_output):
                results, _, _, _, _ = fs.scan_directory(Path.cwd())

        self.assertEqual(results, [])
        self.assertIn("Permission denied", error_output.getvalue())

    def test_scan_skips_file_on_error(self):
        fs = FileScanner()

        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)

            file1 = directory / "first.txt"
            file2 = directory / "second.txt"
            file3 = directory / "third.txt"

            file1.touch()
            file2.touch()
            file3.touch()

            original_get_metadata = fs.get_metadata

            def fake_get_metadata(file):
                if file.name == "second.txt":
                    raise OSError("Permission denied")
                return original_get_metadata(file)

            error_output = io.StringIO()

            with patch.object(fs, "get_metadata", fake_get_metadata):
                with redirect_stderr(error_output):
                    results, num_files, indexed_files, skipped_files, _ = fs.scan_directory(directory)

        self.assertEqual(len(results), 2)
        self.assertEqual(num_files, 3)
        self.assertEqual(indexed_files, 2)
        self.assertEqual(skipped_files, 1)
        self.assertIn("first.txt", [file.name for file in results])
        self.assertIn("third.txt", [file.name for file in results])
        self.assertNotIn("second.txt", [file.name for file in results])
        self.assertIn("Permission denied", error_output.getvalue())

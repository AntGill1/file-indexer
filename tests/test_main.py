import unittest
import tempfile
from pathlib import Path

from file_indexer.main import main
from file_indexer.database import Database

class TestMain(unittest.TestCase):

    def test_main_indexes_files(self):
        with tempfile.TemporaryDirectory() as tempdir:
            with tempfile.TemporaryDirectory() as db_tempdir:
                directory = Path(tempdir)
                db_path = Path(db_tempdir) / "test.db"

                (directory / "test.txt").touch()
                (directory / "example.md").touch()
                (directory / "fun").mkdir()
                (directory / "fun" / "fun.py").touch()

                main(directory, db_path)

                db = Database(db_path)

                results = db.get_metadata()
                result_paths = [result.path for result in results]

                db.close_connection()

                self.assertEqual(len(results), 3)
                self.assertIn(directory / "test.txt", result_paths)
                self.assertIn(directory / "example.md", result_paths)
                self.assertIn(directory / "fun" / "fun.py", result_paths)


    def test_main_no_duplicate_files(self):
        with tempfile.TemporaryDirectory() as tempdir:
            with tempfile.TemporaryDirectory() as db_tempdir:
                directory = Path(tempdir)
                db_path = Path(db_tempdir) / "test.db"

                (directory / "test.txt").touch()
                (directory / "example.md").touch()
                (directory / "fun").mkdir()
                (directory / "fun" / "fun.py").touch()

                main(directory, db_path)
                main(directory, db_path)

                db = Database(db_path)

                results = db.get_metadata()

                db.close_connection()

                result_paths = [result.path for result in results]
                self.assertEqual(len(result_paths), len(set(result_paths)))
                self.assertEqual(len(results), 3)

    def test_main_updates_existing_files(self):
        with tempfile.TemporaryDirectory() as tempdir:
            with tempfile.TemporaryDirectory() as db_tempdir:
                directory = Path(tempdir)
                db_path = Path(db_tempdir) / "test.db"

                test_file = directory / "test.txt"
                test_file.write_text("Hello, World!")
                
                main(directory, db_path)

                db = Database(db_path)
                result1 = db.get_metadata_by_path(test_file)
                db.close_connection()

                test_file.write_text("Goodbye!")

                main(directory, db_path)

                db = Database(db_path)
                result2 = db.get_metadata_by_path(test_file)
                db.close_connection()


                self.assertIsNotNone(result1)
                self.assertIsNotNone(result2)
                self.assertEqual(result1.size, 13)
                self.assertEqual(result2.size, 8)
                self.assertNotEqual(result1.size, result2.size)

    def test_main_removes_deleted_files(self):
        with tempfile.TemporaryDirectory() as tempdir:
            with tempfile.TemporaryDirectory() as db_tempdir:
                directory = Path(tempdir)
                db_path = Path(db_tempdir) / "test.db"

                test_file1 = (directory / "test.txt")
                test_file2 =(directory / "example.md")

                test_file1.touch()
                test_file2.touch()

                main(directory, db_path)

                db = Database(db_path)
                results = db.get_metadata()
                db.close_connection()

                test_file2.unlink()

                main(directory, db_path)

                db = Database(db_path)
                results = db.get_metadata()
                db.close_connection()

                self.assertEqual(len(results), 1)
                self.assertEqual(results[0].path, test_file1)
                self.assertFalse(test_file2.exists())
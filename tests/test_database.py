import unittest
from unittest.mock import patch
import sqlite3
from datetime import datetime, date
from pathlib import Path
from file_indexer.database import Database
from file_indexer.models import FileMetadata

# python -m unittest discover -s tests -v


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.db = Database(":memory:")
        self.db.create_table()

    def tearDown(self):
        self.db.close_connection()

    def create_test_metadata(
        self,
        name="test.txt",
        extension=".txt",
        size=100,
        modified_date=None,
        path="C:/test/test.txt",
    ):
        return FileMetadata(
            name=name,
            extension=extension,
            size=size,
            modified_date=(
                modified_date if modified_date is not None else datetime.now()
            ),
            path=Path(path),
        )

    def test_create_table(self):
        rows = self.db.cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='metadata'"
        ).fetchall()
        self.assertEqual(len(rows), 1)

    def test_insert_metadata(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        row = self.db.cursor.execute(
            "SELECT name, extension, size, modified_date, path FROM metadata"
        ).fetchone()

        self.assertEqual(row[0], "test.txt")
        self.assertEqual(row[1], ".txt")
        self.assertEqual(row[2], 100)
        self.assertEqual(row[3], metadata.modified_date.isoformat())
        self.assertEqual(row[4], str(Path("C:/test/test.txt")))

    def test_multiple_insert_metadata(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.pdf", ".pdf", 250, None, "C:/test/example.pdf"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        names = self.db.cursor.execute(
            "SELECT name FROM metadata ORDER BY name"
        ).fetchall()

        self.assertEqual(len(names), 3)
        self.assertEqual(
            {row[0] for row in names}, {"test.txt", "example.pdf", "prototype.py"}
        )

    def test_empty_insert_metadata(self):
        self.db.insert_metadata([])

        row = self.db.cursor.execute("Select * FROM metadata").fetchone()

        self.assertIsNone(row)

    def test_duplicate_path(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(size=10000)

        self.db.insert_metadata([metadata])
        self.db.insert_metadata([metadata2])

        result = self.db.get_metadata_by_path(metadata.path)

        self.assertIsInstance(result, FileMetadata)
        self.assertEqual(result.name, "test.txt")
        self.assertEqual(result.extension, ".txt")
        self.assertEqual(result.size, 10000)
        self.assertEqual(result.modified_date, metadata2.modified_date)
        self.assertEqual(result.path, Path("C:/test/test.txt"))

    def test_retrieve_metadata(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        result = self.db.get_metadata()

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].size, 100)
        self.assertEqual(result[0].modified_date, metadata.modified_date)
        self.assertEqual(result[0].path, Path("C:/test/test.txt"))

    def test_retrieve_multiple_metadata(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.pdf", ".pdf", 250, None, "C:/test/example.pdf"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        results = self.db.get_metadata()

        self.assertEqual(len(results), 3)
        self.assertIsInstance(results[0], FileMetadata)
        self.assertIsInstance(results[1], FileMetadata)
        self.assertIsInstance(results[2], FileMetadata)

        self.assertEqual(results[1].name, "example.pdf")
        self.assertEqual(results[1].extension, ".pdf")
        self.assertEqual(results[1].size, 250)
        self.assertEqual(results[1].path, Path("C:/test/example.pdf"))

        self.assertEqual(results[2].name, "prototype.py")
        self.assertEqual(results[2].extension, ".py")
        self.assertEqual(results[2].size, 1000)
        self.assertEqual(results[2].path, Path("D:/program/prototype.py"))

    def test_retrieve_empty_database(self):

        results = self.db.get_metadata()

        self.assertEqual(results, [])

    def test_retrieve_metadata_by_path(self):

        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        result = self.db.get_metadata_by_path("C:/test/test.txt")

        self.assertIsInstance(result, FileMetadata)
        self.assertEqual(result.name, "test.txt")
        self.assertEqual(result.extension, ".txt")
        self.assertEqual(result.size, 100)
        self.assertEqual(result.modified_date, metadata.modified_date)
        self.assertEqual(result.path, Path("C:/test/test.txt"))

    def test_retrieve_metadata_invalid_path(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        result = self.db.get_metadata_by_path("C:/test/example.pdf")

        self.assertIsNone(result)

    def test_search_metadata_by_name(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.pdf", ".pdf", 250, None, "C:/test/example.pdf"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(name="test.txt")

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].size, 100)
        self.assertEqual(result[0].modified_date, metadata.modified_date)
        self.assertEqual(result[0].path, Path("C:/test/test.txt"))

    def test_search_metadata_by_partial_name(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "test_example.pdf", ".pdf", 250, None, "C:/test/example.pdf"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(name="test")

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "test_example.pdf")

    def test_search_metadata_by_case_sensitivity(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "TEST_example.pdf", ".pdf", 250, None, "C:/test/example.pdf"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(name="test")

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "TEST_example.pdf")

    def test_search_metadata_by_extension(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(extension=".txt")

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "example.txt")
        self.assertEqual(result[1].extension, ".txt")

    def test_search_metadata_by_size(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(size=1000)

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "prototype.py")
        self.assertEqual(result[0].extension, ".py")
        self.assertEqual(result[0].size, 1000)

    def test_search_metadata_by_extension_size(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(extension=".txt", size=250)

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "example.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].size, 250)

    def test_search_metadata_no_match(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        result = self.db.search_metadata(extension=".py")

        self.assertEqual(result, [])

    def test_search_metadata_no_criteria(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        with patch.object(
            self.db, "get_metadata", wraps=self.db.get_metadata
        ) as mock_get:
            result = self.db.search_metadata()

            mock_get.assert_called_once()

        self.assertEqual(len(result), 3)

    def test_search_metadata_min_size(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(min_size=250)

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "example.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].size, 250)

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "prototype.py")
        self.assertEqual(result[1].extension, ".py")
        self.assertEqual(result[1].size, 1000)

    def test_search_metadata_max_size(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(max_size=250)

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].size, 100)

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "example.txt")
        self.assertEqual(result[1].extension, ".txt")
        self.assertEqual(result[1].size, 250)

    def test_search_metadata_by_size_range(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(min_size=50, max_size=150)

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].size, 100)

    def test_search_metadata_by_size_range_no_match(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(min_size=5000, max_size=10000)

        self.assertEqual(result, [])

    def test_search_metadata_by_date(self):
        metadata = self.create_test_metadata(modified_date=date(2026, 12, 16))
        metadata2 = self.create_test_metadata(
            "example.txt",
            ".txt",
            250,
            datetime(2026, 11, 25, 14, 12),
            "C:/test/example.txt",
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, date(2026, 11, 11), "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(modified_date=date(2026, 11, 11))

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "prototype.py")
        self.assertEqual(result[0].extension, ".py")
        self.assertEqual(result[0].modified_date, datetime(2026, 11, 11))

    def test_search_metadata_by_start_date(self):
        metadata = self.create_test_metadata(modified_date=date(2026, 12, 16))
        metadata2 = self.create_test_metadata(
            "example.md",
            ".md",
            250,
            datetime(2026, 11, 25, 14, 12),
            "C:/test/example.md",
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, date(2026, 11, 11), "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(start_date=date(2026, 11, 25))

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].modified_date, datetime(2026, 12, 16))

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "example.md")
        self.assertEqual(result[1].extension, ".md")
        self.assertEqual(result[1].modified_date, datetime(2026, 11, 25, 14, 12))

    def test_search_metadata_by_end_date(self):
        metadata = self.create_test_metadata(modified_date=date(2026, 12, 16))
        metadata2 = self.create_test_metadata(
            "example.md",
            ".md",
            250,
            datetime(2026, 11, 25, 14, 12),
            "C:/test/example.md",
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, date(2026, 11, 11), "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(end_date=date(2026, 11, 25))

        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "example.md")
        self.assertEqual(result[0].extension, ".md")
        self.assertEqual(result[0].modified_date, datetime(2026, 11, 25, 14, 12))

        self.assertIsInstance(result[1], FileMetadata)
        self.assertEqual(result[1].name, "prototype.py")
        self.assertEqual(result[1].extension, ".py")
        self.assertEqual(result[1].modified_date, datetime(2026, 11, 11))

    def test_search_metadata_by_date_range(self):
        metadata = self.create_test_metadata(modified_date=date(2026, 12, 16))
        metadata2 = self.create_test_metadata(
            "example.md",
            ".md",
            250,
            datetime(2026, 11, 25, 14, 12),
            "C:/test/example.md",
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, date(2026, 11, 11), "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(
            start_date=date(2026, 11, 15), end_date=date(2026, 12, 10)
        )

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "example.md")
        self.assertEqual(result[0].extension, ".md")
        self.assertEqual(result[0].modified_date, datetime(2026, 11, 25, 14, 12))

    def test_search_metadata_by_path(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(path=Path("C:/test/example.txt"))

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "example.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].path, Path("C:/test/example.txt"))

    def test_search_metadata_by_path_string(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        result = self.db.search_metadata(path="C:/test/test.txt")

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], FileMetadata)
        self.assertEqual(result[0].name, "test.txt")
        self.assertEqual(result[0].extension, ".txt")
        self.assertEqual(result[0].path, Path("C:/test/test.txt"))

    def test_update_metadata(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        update = self.create_test_metadata(size=10000)
        self.db.update_metadata(update)

        result = self.db.get_metadata_by_path(metadata.path)

        self.assertIsInstance(result, FileMetadata)
        self.assertEqual(result.name, "test.txt")
        self.assertEqual(result.extension, ".txt")
        self.assertEqual(result.size, 10000)
        self.assertEqual(result.path, Path("C:/test/test.txt"))

    def test_update_metadata_modified_date(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        update = self.create_test_metadata(modified_date=date(2026, 12, 15))
        self.db.update_metadata(update)

        result = self.db.get_metadata_by_path(metadata.path)

        self.assertIsInstance(result, FileMetadata)
        self.assertEqual(result.name, "test.txt")
        self.assertEqual(result.extension, ".txt")
        self.assertEqual(result.size, 100)
        self.assertEqual(result.modified_date, datetime(2026, 12, 15))
        self.assertEqual(result.path, Path("C:/test/test.txt"))

    def test_update_metadata_path_not_in_table(self):
        metadata = self.create_test_metadata()

        self.db.update_metadata(metadata)

        self.assertIsNone(self.db.get_metadata_by_path(metadata.path))
        self.assertEqual(len(self.db.get_metadata()), 0)

    def test_delete_metadata(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        self.db.delete_metadata(metadata)
        result = self.db.get_metadata()

        self.assertEqual(result, [])

    def test_delete_metadata_path_not_in_table(self):
        metadata = self.create_test_metadata()

        self.db.insert_metadata([metadata])

        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )

        self.db.delete_metadata(metadata2)
        result = self.db.get_metadata_by_path(metadata.path)

        self.assertIsInstance(result, FileMetadata)
        self.assertEqual(result.name, "test.txt")
        self.assertEqual(result.extension, ".txt")
        self.assertEqual(result.size, 100)
        self.assertEqual(result.path, metadata.path)

    def test_sync_removes_deleted_files(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "C:/test/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        scanned = [metadata, metadata2]

        self.db.sync_metadata(Path("C:/test"), scanned, 0, False)

        result = self.db.get_metadata()
        result_path = [item.path for item in result]

        self.assertEqual(len(result), 2)
        self.assertIn(metadata.path, result_path)
        self.assertIn(metadata2.path, result_path)
        self.assertNotIn(metadata3.path, result_path)

    def test_sync_preserves_other_directories(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        scanned = [metadata, metadata2]

        self.db.sync_metadata(Path("C:/test"), scanned, 0, False)

        result = self.db.get_metadata()
        result_path = [item.path for item in result]

        self.assertEqual(len(result), 3)
        self.assertIn(metadata.path, result_path)
        self.assertIn(metadata2.path, result_path)
        self.assertIn(metadata3.path, result_path)

    def test_sync_skipped_files(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "C:/test/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        scanned = [metadata, metadata2]

        self.db.sync_metadata(Path("C:/test"), scanned, 1, False)

        result = self.db.get_metadata()
        result_path = [item.path for item in result]

        self.assertEqual(len(result), 3)
        self.assertIn(metadata.path, result_path)
        self.assertIn(metadata2.path, result_path)
        self.assertIn(metadata3.path, result_path)

    def test_sync_directory_errors(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "C:/test/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        scanned = [metadata, metadata2]

        self.db.sync_metadata(Path("C:/test"), scanned, 0, True)

        result = self.db.get_metadata()
        result_path = [item.path for item in result]

        self.assertEqual(len(result), 3)
        self.assertIn(metadata.path, result_path)
        self.assertIn(metadata2.path, result_path)
        self.assertIn(metadata3.path, result_path)

    def test_sync_empty_directory(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "C:/test/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        scanned = []

        self.db.sync_metadata("C:/test", scanned, 0, False)

        result = self.db.get_metadata()
        result_path = [item.path for item in result]

        self.assertEqual(len(result), 0)
        self.assertNotIn(metadata.path, result_path)
        self.assertNotIn(metadata2.path, result_path)
        self.assertNotIn(metadata3.path, result_path)

    def test_clear_database(self):
        metadata = self.create_test_metadata()
        metadata2 = self.create_test_metadata(
            "example.txt", ".txt", 250, None, "C:/test/example.txt"
        )
        metadata3 = self.create_test_metadata(
            "prototype.py", ".py", 1000, None, "D:/program/prototype.py"
        )

        self.db.insert_metadata([metadata, metadata2, metadata3])

        self.db.clear_database()

        result = self.db.get_metadata()

        self.assertEqual(result, [])
        self.assertIsNone(self.db.get_metadata_by_path(metadata.path))
        self.assertIsNone(self.db.get_metadata_by_path(metadata2.path))
        self.assertIsNone(self.db.get_metadata_by_path(metadata3.path))

    def test_close_connection(self):
        self.db.close_connection()

        metadata = self.create_test_metadata()

        with self.assertRaises(sqlite3.DatabaseError):
            self.db.insert_metadata([metadata])

import sqlite3
from datetime import datetime
from pathlib import Path
from file_indexer.models import FileMetadata


class Database:

    def __init__(self, database_path):
        self.conn = sqlite3.connect(database_path)
        self.cursor = self.conn.cursor()

    def create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS metadata (
                name TEXT NOT NULL,
                extension TEXT NOT NULL,
                size INTEGER,
                modified_date TEXT NOT NULL,
                path TEXT NOT NULL PRIMARY KEY
            )
        """)
        self.commit()

    def insert_metadata(self, results):
        try:
            self.cursor.executemany(
                """
                INSERT INTO metadata (name, extension, size, modified_date, path)
                VALUES (?,?,?,?,?)
                ON CONFLICT(path) DO UPDATE SET
                    name = excluded.name,
                    extension = excluded.extension,
                    size = excluded.size,
                    modified_date = excluded.modified_date
                """,
                [
                    (
                        metadata.name,
                        metadata.extension,
                        metadata.size,
                        metadata.modified_date.isoformat(),
                        str(metadata.path),
                    )
                    for metadata in results
                ],
            )
            self.commit()
        except sqlite3.Error:
            self.conn.rollback()
            raise

    # Retrieving
    def get_metadata(self):
        self.cursor.execute("SELECT * FROM metadata")

        results = self.cursor.fetchall()

        return self._convert_to_metadata(results)

    def get_metadata_by_path(self, filepath):

        self.cursor.execute(
            "SELECT * from metadata WHERE path = ?", (str(Path(filepath)),)
        )

        result = self.cursor.fetchone()

        if result is None:
            return None

        return self._convert_to_metadata([result])[0]

    # Searching
    def search_metadata(
        self,
        name=None,
        extension=None,
        size=None,
        modified_date=None,
        path=None,
        min_size=None,
        max_size=None,
        start_date=None,
        end_date=None,
    ):
        condition = []
        parameters = []

        if name is not None:
            condition.append("name LIKE ?")
            parameters.append(f"%{name}%")

        if extension is not None:
            condition.append("extension = ?")
            parameters.append(extension)

        if size is not None:
            condition.append("size = ?")
            parameters.append(size)

        if min_size is not None:
            condition.append("size >= ?")
            parameters.append(min_size)

        if max_size is not None:
            condition.append("size <= ?")
            parameters.append(max_size)

        if modified_date is not None:
            condition.append("date(modified_date) = date(?)")
            parameters.append(modified_date.isoformat())

        if start_date is not None:
            condition.append("date(modified_date) >= date(?)")
            parameters.append(start_date.isoformat())

        if end_date is not None:
            condition.append("date(modified_date) <= date(?)")
            parameters.append(end_date.isoformat())

        if path is not None:
            condition.append("path = ?")
            parameters.append(str(Path(path)))

        where = " AND ".join(condition)

        if not condition:
            return self.get_metadata()

        query = "SELECT * from metadata WHERE " + where

        self.cursor.execute(query, parameters)

        results = self.cursor.fetchall()

        return self._convert_to_metadata(results)

    # Managing
    def update_metadata(self, metadata):
        try:
            query = """
                    UPDATE metadata
                    SET name = ?, extension = ?, size = ?, modified_date = ?
                    WHERE path = ?
                    """
            self.cursor.execute(
                query,
                (
                    metadata.name,
                    metadata.extension,
                    metadata.size,
                    metadata.modified_date.isoformat(),
                    str(metadata.path),
                ),
            )

            self.commit()
        except sqlite3.Error:
            self.conn.rollback()
            raise

    def delete_metadata(self, metadata):
        try:
            query = """
                    DELETE FROM metadata
                    WHERE path = ?
                    """
            self.cursor.execute(query, (str(metadata.path),))

            self.commit()
        except sqlite3.Error:
            self.conn.rollback()
            raise

    def clear_database(self):
        try:
            query = "DELETE FROM metadata"

            self.cursor.execute(query)

            self.commit()
        except sqlite3.Error:
            self.conn.rollback()
            raise

    def _convert_to_metadata(self, results):
        all_results = []
        for m in results:
            name = m[0]
            extension = m[1]
            size = m[2]
            modified_date = datetime.fromisoformat(m[3])
            path = Path(m[4])

            fmd = FileMetadata(name, extension, size, modified_date, path)
            all_results.append(fmd)

        return all_results

    def sync_metadata(self, directory, scanned_files, skipped_files, scan_errors):
        directory = Path(directory).resolve()
        results = self.get_metadata()
        scanned_paths = {metadata.path.resolve() for metadata in scanned_files}

        if skipped_files > 0 or scan_errors:
            return

        for result in results:
            if result.path.resolve().is_relative_to(directory):
                if result.path.resolve() not in scanned_paths:

                    self.delete_metadata(result)

    def commit(self):
        self.conn.commit()

    def close_connection(self):
        self.conn.close()

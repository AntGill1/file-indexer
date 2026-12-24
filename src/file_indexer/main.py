import sys
from file_indexer.scanner import FileScanner
from file_indexer.database import Database
from pathlib import Path


def main(directory, db_name="Files.db"):
    fs = FileScanner()
    db = Database(db_name)
    try:
        db.create_table()
        results, num_files, indexed_files, skipped_files, scan_errors = fs.scan_directory(directory)

        db.insert_metadata(results)
        db.sync_metadata(directory, results, skipped_files, scan_errors)
        print(
            "Scan complete!\n"
            f"Files found: {num_files}\n"
            f"Files indexed: {indexed_files}\n"
            f"Files skipped: {skipped_files}\n"
            f"Database: {db_name}"
        )
    finally:
        db.close_connection()


if __name__ == "__main__":
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()

    if not directory.exists():
        sys.exit(f"Error: path does not exist: {directory}")
    if not directory.is_dir():
        sys.exit(f"Error: not a directory: {directory}")
    main(directory)

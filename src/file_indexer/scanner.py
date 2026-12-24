import sys
from pathlib import Path
from datetime import datetime
from file_indexer.models import FileMetadata


class FileScanner:

    def get_metadata(self, file):
        # Get metadata and things for the file and return...
        stat = file.stat()
        return FileMetadata(
            name=file.name,
            extension=file.suffix,
            size=stat.st_size,
            modified_date=datetime.fromtimestamp(stat.st_mtime),
            path=file,
        )

    def scan_directory(self, directory_path):
        num_files = 0
        skipped_files = 0
        self.scanned_errors = False
        results = []

        for root, dirs, files in Path(directory_path).walk(
            on_error=self.handle_walk_error
        ):
            for filename in files:
                num_files += 1
                file_path = root / filename
                try:
                    if not file_path.is_file():
                        skipped_files += 1
                        continue
                    results.append(self.get_metadata(file_path))
                except OSError as e:
                    skipped_files += 1
                    print(f"Warning: skipped {file_path}: {e}", file=sys.stderr)
        indexed_files = len(results)
        return results, num_files, indexed_files, skipped_files, self.scanned_errors

    def handle_walk_error(self, error):
        self.scanned_errors = True
        print(f"Warning: unable to access directory: {error}", file=sys.stderr)

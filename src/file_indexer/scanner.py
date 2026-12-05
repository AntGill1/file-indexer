from pathlib import Path
from datetime import datetime


class FileScanner:

    def get_metadata(self, file):
        #Get metadata and things for the file and return...
        stat = file.stat()
        return FileMetadata(
             name= file.name,
             extension=file.suffix,
             size = stat.st_size,
             modified_date=datetime.fromtimestamp(stat.st_mtime),
             path=file,
            )

    def scan_directory(self, directory_path):
        results = []

        for root, dirs, files in Path(directory_path).walk():
                for filename in files:
                     file_path = root / filename
                     if not file_path.is_file():
                          continue
                     results.append(self.get_metadata(file_path))
        return results

    


class FileMetadata:
    def __init__(self, name, extension, size, modified_date, path):
            self.name = name
            self.extension = extension
            self.size = size
            self.modified_date = modified_date
            self.path = path
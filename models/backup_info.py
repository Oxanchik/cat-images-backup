"""Модели данных для хранения информации о бэкапе"""

import json
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Union


@dataclass
class FileInfo:
    """Информация о загруженном файле"""

    filename: str
    size_bytes: int
    size_kb: float
    upload_time: str
    path: str

    def to_dict(self) -> dict:
        """Конвертировать в словарь"""
        return asdict(self)


@dataclass
class BackupReport:
    """Отчет о бэкапе"""

    folder_name: str
    total_files: int
    total_size_bytes: int
    total_size_kb: float
    files: List[FileInfo]
    backup_date: str

    def save_to_json(self, filename: Union[str, Path]) -> None:
        """Сохранить отчет в JSON файл"""
        data = {
            "folder_name": self.folder_name,
            "total_files": self.total_files,
            "total_size_bytes": self.total_size_bytes,
            "total_size_kb": self.total_size_kb,
            "files": [f.to_dict() for f in self.files],
            "backup_date": self.backup_date
        }

        file_path = Path(filename)

        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    @classmethod
    def create_empty(cls, folder_name: str) -> 'BackupReport':
        """Создать пустой отчет"""
        return cls(
            folder_name=folder_name,
            total_files=0,
            total_size_bytes=0,
            total_size_kb=0.0,
            files=[],
            backup_date=datetime.now().isoformat()
        )

    def add_file(self, file_info: FileInfo) -> None:
        """Добавить файл в отчет"""
        self.files.append(file_info)
        self.total_files = len(self.files)
        self.total_size_bytes += file_info.size_bytes
        self.total_size_kb = round(self.total_size_bytes / 1024, 2)
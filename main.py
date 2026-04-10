"""Главный модуль программы резервного копирования"""

import sys
from datetime import datetime

from config import Config
from core import CatAPIClient, YandexDiskClient
from models import BackupReport

def main():
    """Основная функция программы"""
    print("🐱 Добро пожаловать в Cat Backup to Yandex Disk!")
    print("*"*50)

    # Получаем текст для картинок
    text_input = input("\nВведите текст для картинок (через запятую): ")
    texts = [t.strip() for t in text_input.split(",") if t.strip()]

    if not texts:
        print("Текст не может быть пустым!")
        sys.exit(1)

    # Получаем токен
    token = Config.get_token()

    # Получаем картинки
    print("\nНачинаем резервное копирование...")
    with CatAPIClient() as cat_client:
        images = cat_client.get_multiple_images(texts)

    if not images:
        print("Не удалось получить ни одной картинки!")
        sys.exit(1)

    # Загружаем на диск
    with YandexDiskClient(token) as disk_client:
        if not disk_client.check_access():
            print("Нет доступа к Яндекс.Диску. Проверьте токен.")
            sys.exit(1)

        if not disk_client.create_folder(Config.FOLDER_NAME):
            print("Не удалось создать папку!")
            sys.exit(1)

        uploaded_files = disk_client.upload_multiple_images(Config.FOLDER_NAME, images)

    # Создаем и сохраняем отчет
    report = BackupReport.create_empty(Config.FOLDER_NAME)
    for file_info in uploaded_files:
        report.add_file(file_info)
    timestamp = datetime.now().strftime(Config.DATE_FORMAT)
    filename = f"{Config.OUTPUT_FILE_BASE}_{timestamp}.json" # Генерируем имя файла с датой
    file_path = Config.REPORTS_DIR / filename
    report.save_to_json(file_path)
    print(f"\n✅ Отчет сохранен в {file_path}")

    # Выводим статистику
    print("\n" + "*"*50)
    print("СТАТИСТИКА ЗАГРУЗКИ")
    print("*"*50)
    print(f"Загружено: {len(uploaded_files)} из {len(images)} файлов")
    print(f"Общий размер: {report.total_size_kb:.2f} KB")
    print(f"Папка на диске: {Config.FOLDER_NAME}")


if __name__ == "__main__":
    main()
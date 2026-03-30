"""Главный модуль программы резервного копирования"""

import sys
from datetime import datetime

import requests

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
    try:
        token = Config.get_token()
    except ConnectionError as e:
        print(f"\nОшибка сети: {e}")
        print("Проверьте подключение к интернету и запустите программу снова")
        sys.exit(1)
    except TimeoutError as e:
        print(f"\nИстекло время ожидания: {e}")
        print("Сервер Яндекс.Диска не отвечает. Попробуйте позже.")
        sys.exit(1)
    except ValueError as e:
        print(f"\n{e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nНеожиданная ошибка: {e}")
        sys.exit(1)

    # Получаем картинки
    print("\nНачинаем резервное копирование...")
    cat_client = CatAPIClient()
    images = cat_client.get_multiple_images(texts)

    if not images:
        print("Не удалось получить ни одной картинки!")
        sys.exit(1)

    # Загружаем на диск
    disk_client = YandexDiskClient(token)
    try:
        if not disk_client.check_access():
            print("Нет доступа к Яндекс.Диску. Проверьте токен.")
            sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("Нет соединения с интернетом!")
        print("Проверьте подключение и запустите программу снова")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("Таймаут при подключении к Яндекс.Диску!")
        print("Попробуйте позже")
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
"""Клиент для работы с REST API Яндекс.Диска"""

import re
import time
from datetime import datetime
from typing import Optional, List

import requests
from tqdm import tqdm
from colorama import Fore, Style

from config import Config
from models import FileInfo


class YandexDiskClient:
    """Клиент для загрузки файлов на Яндекс Диск"""

    def __init__(self, token: str, timeout: int = None):
        self._token = token
        self._api_url = Config.YANDEX_DISK_API_URL
        self._timeout = timeout if timeout is not None else Config.READ_TIMEOUT
        self._session = requests.Session()
        self._session.timeout = (Config.CONNECT_TIMEOUT, self._timeout)
        self._session.headers.update({
            'Authorization': f'OAuth {token}',
            'Content-Type': 'application/json',
            'User-Agent': 'CatBackup/1.0'
        })

    def __enter__(self):
        """Вход в контекстный менеджер"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Выход из контекстного менеджера - гарантированно закрываем сессию"""
        self._session.close()

    def check_access(self) -> bool:
        """
        Проверить доступ к Яндекс Диску с текущим токеном

        Returns:
            bool: True если доступ есть, False если нет

        Raises:
            ConnectionError: Если нет соединения
            TimeoutError: Если превышено время ожидания

        """
        try:
            response = requests.get(
                self._api_url,
                headers={'Authorization': f'OAuth {self._token}'},
                timeout=(Config.CONNECT_TIMEOUT, Config.CHECK_TIMEOUT)
            )

            if response.status_code == 200:
                return True
            elif response.status_code == 401:
                print(f"{Fore.RED}Токен недействителен или истек{Style.RESET_ALL}")
                return False
            else:
                print(f"{Fore.YELLOW}Ошибка доступа к диску: {response.status_code}{Style.RESET_ALL}")
                return False

        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"{Fore.YELLOW}Нет соединения с Яндекс.Диском{Style.RESET_ALL}")
        except requests.exceptions.Timeout:
            raise TimeoutError(f"{Fore.YELLOW}Таймаут при подключении к Яндекс.Диску{Style.RESET_ALL}")
        except requests.exceptions.RequestException as e:
            raise ConnectionError(f"{Fore.YELLOW}Ошибка подключения: {e}{Style.RESET_ALL}")

    def create_folder(self, folder_name: str) -> bool:
        """Создать папку на диске"""
        url = f"{self._api_url}/resources"
        params = {"path": f"/{folder_name}"}

        try:
            response = requests.put(url, headers=self._session.headers, params=params)

            if response.status_code in (201, 409):
                if response.status_code == 201:
                    print(f"{Fore.GREEN}✅ Папка '{folder_name}' успешно создана{Style.RESET_ALL}")
                else:
                    print(f"{Fore.GREEN}Папка '{folder_name}' уже существует{Style.RESET_ALL}")
                return True
            else:
                print(f"{Fore.RED}Ошибка создания папки: {response.status_code}{Style.RESET_ALL}")
                return False

        except Exception as e:
            print(f"{Fore.RED}Ошибка: {e}{Style.RESET_ALL}")
            return False

    def get_upload_url(self, folder_name: str, filename: str) -> Optional[str]:
        """Получить URL для загрузки файла"""
        url = f"{self._api_url}/resources/upload"
        params = {
            "path": f"/{folder_name}/{filename}",
            "overwrite": True
        }

        try:
            response = self._session.get(url, params=params)
            response.raise_for_status()
            return response.json().get("href")

        except requests.exceptions.RequestException as e:
            print(f"{Fore.RED}Ошибка получения URL для {filename}: {e}{Style.RESET_ALL}")
            return None

    def upload_image(self, folder_name: str, filename: str, image_data: bytes) -> Optional[FileInfo]:
        """
        Загрузить изображение на диск

        Returns:
            FileInfo или None при ошибке

        """
        upload_url = self.get_upload_url(folder_name, filename)

        if not upload_url:
            return None

        try:
            response = requests.put(upload_url, data=image_data, timeout=self._timeout)
            response.raise_for_status()

            return FileInfo(
                filename=filename,
                size_bytes=len(image_data),
                size_kb=round(len(image_data) / 1024, 2),
                upload_time=datetime.now().isoformat(),
                path=f"/{folder_name}/{filename}"
            )

        except requests.exceptions.RequestException as e:
            print(f"Ошибка загрузки {filename}: {e}")
            return None

    @staticmethod
    def _sanitize_filename(text: str) -> str:
        """
        Очистить имя файла от запрещенных символов, заменив их на подчеркивания
        Дополнительно удаляем кавычки и другие проблемные символы

        Args:
            text: Исходный текст

        Returns:
            Безопасное имя файла

        """

        # Кавычки не нужны в имени, но могут отделять слова, заменяем на _
        quotes = '"\'«»„“‹›‚‘’｢｣'
        for quote in quotes:
            text = text.replace(quote, '_')

        # Запрещенные символы в Windows: \ / : * ? " < > | заменяем на _
        forbidden_chars = r'[\\/*?:"<>|]'
        safe_text = re.sub(forbidden_chars, '_', text)

        # Заменяем пробелы на подчеркивания для читаемости
        safe_text = safe_text.replace(' ', '_')

        # Схлопываем множественные подчеркивания в одно
        safe_text = re.sub(r'_+', '_', safe_text)

        # Удаляем пробелы, подчеркивания и точки в начале и конце
        safe_text = safe_text.strip('_. ')

        # Если имя стало пустым, используем дефолтное
        if not safe_text:
            safe_text = "image"

        # Ограничиваем длину (255 символов для Windows)
        if len(safe_text) > 200:
            safe_text = safe_text[:200]

        return safe_text

    def upload_multiple_images(self, folder_name: str, images: dict) -> List[FileInfo]:
        """
        Загрузить несколько изображений с прогресс-баром

        Args:
            folder_name: Имя папки на диске
            images: Словарь {текст: байты_картинки}

        Returns:
            Список информации о загруженных файлах

        """
        uploaded_files = []

        with tqdm(total=len(images),
                  desc=f"{Fore.GREEN}Загрузка на Яндекс Диск{Style.RESET_ALL}",
                  unit="файл",
                  colour="green",
                  bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]",
                  ncols=80) as pbar:
            for text, image_data in images.items():
                safe_name = self._sanitize_filename(text)
                filename = f"{safe_name}.jpg"
                display_name = safe_name[:25] if len(safe_name) > 25 else safe_name
                pbar.set_postfix_str(f"{Fore.GREEN}{display_name}{Style.RESET_ALL}")

                file_info = self.upload_image(folder_name, filename, image_data)
                if file_info:
                    uploaded_files.append(file_info)
                else:
                    pbar.set_postfix({"статус": f"{Fore.RED}не загрузилась{Style.RESET_ALL}"})
                    time.sleep(0.5)

                pbar.update(1)

        print()

        return uploaded_files
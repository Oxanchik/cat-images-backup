"""Клиент для работы с API cataas.com"""

import urllib.parse
from typing import Optional, Tuple, Dict

import requests
from colorama import Fore, Style

from config import Config


class CatAPIClient:
    """Клиент для получения картинок кошек"""

    def __init__(self, timeout: int = None):
        self._base_url = Config.CAT_API_BASE_URL
        self._timeout = timeout if timeout is not None else Config.READ_TIMEOUT
        self._session = requests.Session()
        self._session.timeout = (Config.CONNECT_TIMEOUT, self._timeout)
        self._session.headers.update({
            'User-Agent': 'CatBackup/1.0',
            'Accept': 'image/jpeg,image/png,image/*'
        })

    def __enter__(self):
        """Вход в контекстный менеджер"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Выход из контекстного менеджера - гарантированно закрываем сессию"""
        self._session.close()

    def _check_connection(self) -> bool:
        """
        Проверить соединение с сайтом cataas.com

        Returns:
            bool: True если сайт доступен, False если нет

        """
        try:
            response = self._session.get(self._base_url, timeout=(Config.CONNECT_TIMEOUT, Config.CHECK_TIMEOUT))
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def get_cat_image(self, text: str) -> Tuple[Optional[bytes], Optional[str]]:
        """
        Получить картинку кошки с текстом

        Args:
            text: Текст для картинки

        Returns:
            Tuple[Optional[bytes], Optional[str]]:
                - (bytes, None) - картинка получена успешно
                - (None, "error_type") - ошибка

            Типы ошибок:
                - "no_content" - пустой ответ
                - "http_XXX" - HTTP ошибка
                - "network" - Если нет соединения
                - "timeout" - Если превышено время ожидания
                - "request_error: ..." - другая ошибка requests

        """
        safe_text = urllib.parse.quote(text)
        url = f"{self._base_url}/cat/cute/says/{safe_text}"

        try:
            response = self._session.get(url)
            if response.status_code == 200:
                if response.content:
                    return response.content, None
                else:
                    return None, "no_content"
            else:
                return None, f"http_{response.status_code}"

        except requests.exceptions.ConnectionError:
            return None, "network"
        except requests.exceptions.Timeout:
            return None, "timeout"
        except requests.exceptions.RequestException as e:
            print(f"{Fore.RED}Ошибка при загрузке картинки '{text}': {e}{Style.RESET_ALL}")
            return None, f"request_error: {str(e)}"

    def get_multiple_images(self, texts: list) -> Dict[str, bytes]:
        """
        Получить несколько картинок

        Returns:
            Dict[str, bytes]: Словарь {текст: байты_картинки} только для успешных загрузок

        """
        results = {}
        failed = []

        for text in texts:
            print(f"Загрузка: '{text[:30]}'...", end=" ", flush=True)
            image_data, error_type = self.get_cat_image(text)

            if image_data:
                results[text] = image_data
                print(f"{Fore.GREEN}✅{Style.RESET_ALL}")
            else:
                failed.append((text, error_type))

                if error_type == "network":
                    print(f"{Fore.RED}нет соединения{Style.RESET_ALL}")
                elif error_type == "timeout":
                    print(f"{Fore.RED}истекло время ожидания{Style.RESET_ALL}")
                elif error_type == "no_content":
                    print(f"{Fore.RED}пустой ответ от сервера{Style.RESET_ALL}")
                elif error_type and error_type.startswith("http_"):
                    http_code = error_type.split("_")[1]
                    if http_code == "404":
                        print(f"{Fore.RED}картинка не найдена{Style.RESET_ALL}")
                    elif http_code == "429":
                        print(f"{Fore.RED}слишком много запросов, подождите{Style.RESET_ALL}")
                    else:
                        print(f"{Fore.RED}HTTP {http_code}{Style.RESET_ALL}")
                else:
                    print(f"{Fore.RED}ошибка: {error_type}{Style.RESET_ALL}")
        print()

        site_available = self._check_connection()

        if results:
            print(f"Получено картинок: {len(results)} из {len(texts)}")

        else:
            print(f"{Fore.RED}\nНе удалось загрузить ни одной картинки!{Style.RESET_ALL}")
            print("Возможные причины:")
            print("- Нет соединения с интернетом")
            print("- Сайт cataas.com недоступен")
            print("- Неверный текст (специальные символы)")

            if not site_available:
                print(f"\n{Fore.YELLOW}Сайт cataas.com недоступен. Проверьте соединение.{Style.RESET_ALL}")

        # Если часть картинок не загрузилась
        if failed and results:
            print(f"\n{Fore.YELLOW}Не удалось загрузить {len(failed)} из {len(texts)} картинок:{Style.RESET_ALL}")
            for text, error in failed[:5]:
                print(f"- '{text[:40]}': {error}")
            if len(failed) > 5:
                print(f"... и еще {len(failed) - 5}")
            if not site_available:
                print(f"\n{Fore.YELLOW}Сайт cataas.com недоступен. Проверьте соединение.{Style.RESET_ALL}")

        return results
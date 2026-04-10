"""Конфигурационные параметры приложения"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple, Optional

import requests
from colorama import Fore, Style
from dotenv import load_dotenv, set_key, unset_key

# Загружаем переменные из .env
load_dotenv()

@dataclass
class Config:
    """Класс конфигурации"""

    # API
    CAT_API_BASE_URL: str = "https://cataas.com"
    YANDEX_DISK_API_URL: str = "https://cloud-api.yandex.net/v1/disk"

    # Настройки приложения
    FOLDER_NAME: str = "PYAPI-146"
    DATE_FORMAT: str = "%Y-%m-%d_%H-%M-%S"
    CONNECT_TIMEOUT: int = 5
    CHECK_TIMEOUT: int = 10
    READ_TIMEOUT: int = 30

    # Пути
    PROJECT_ROOT: Path = Path(__file__).parent.resolve()
    REPORTS_DIR: Path = PROJECT_ROOT / "reports"
    OUTPUT_FILE_BASE: str = "upload_info"
    ENV_PATH: Path = PROJECT_ROOT / ".env"

    # Переменные окружения
    YANDEX_TOKEN = os.getenv("YANDEX_TOKEN")

    @classmethod
    def _remove_token_from_env(cls) -> None:
        """Удалить YANDEX_TOKEN из .env файла с помощью unset_key"""
        if cls.ENV_PATH.exists():
            try:
                unset_key(str(cls.ENV_PATH), "YANDEX_TOKEN")
                print(f"{Fore.YELLOW}Недействительный токен удален из {cls.ENV_PATH}{Style.RESET_ALL}")
            except Exception as e:
                print(f"{Fore.YELLOW}Не удалось удалить токен из .env: {e}{Style.RESET_ALL}")

    @classmethod
    def _validate_token(cls, token: str) -> Tuple[bool, Optional[str]]:
        """
        Проверить валидность токена через API Яндекс.Диска

        Args:
            token: Токен для проверки

        Returns:
            Tuple[bool, Optional[str]]:
                - (True, None) - токен валидный
                - (False, "invalid") - токен невалидный
                - (False, "network") - ошибка сети/соединения
                - (False, "timeout") - истекло время ожидания
                - (False, "encoding") - ошибка кодировки (не-ASCII символы)
                - (False, "error_msg") - другая ошибка

        """
        try:
            try:
                token.encode('ascii')
            except UnicodeEncodeError:
                return False, "encoding"

            url = f"{cls.YANDEX_DISK_API_URL}"
            headers = {"Authorization": f"OAuth {token}"}

            response = requests.get(
                url,
                headers=headers,
                timeout=(Config.CONNECT_TIMEOUT, Config.CHECK_TIMEOUT)
            )

            if response.status_code == 200:
                return True, None
            elif response.status_code == 401:
                return False, "invalid"
            else:
                # Другие ошибки (500 Internal Server Error, 403 Forbidden и т.д.)
                return False, f"http_{response.status_code}"

        except requests.exceptions.ConnectionError:
            return False, "network"
        except requests.exceptions.Timeout:
            return False, "timeout"
        except requests.exceptions.RequestException as e:
            return False, f"request_error: {str(e)}"

    @classmethod
    def get_token(cls) -> str:
        """
        Получить токен из файла или запросить у пользователя

        Returns:
            str: Валидный токен Яндекс Диска

        Raises:
            ValueError: Если токен не введен
            ConnectionError: Если нет соединения
            TimeoutError: Если превышено время ожидания

        """
        YANDEX_TOKEN = cls.YANDEX_TOKEN
        if YANDEX_TOKEN:
            print(f"{Fore.CYAN}Проверка токена из переменной окружения...{Style.RESET_ALL}")
            is_valid, error_type = cls._validate_token(YANDEX_TOKEN)

            if is_valid:
                print(f"{Fore.GREEN}✅ Токен загружен из переменной окружения{Style.RESET_ALL}")
                return YANDEX_TOKEN
            else:
                if error_type == "invalid":
                    print(f"{Fore.RED}Токен в переменной окружения недействителен{Style.RESET_ALL}")
                    cls._remove_token_from_env()
                    cls.YANDEX_TOKEN = None
                    print("Недействительный токен удален. Будет запрошен новый.")
                elif error_type == "network":
                    print(f"{Fore.YELLOW}Не удалось проверить токен: нет соединения с интернетом{Style.RESET_ALL}")
                    print(f"{Fore.YELLOW}Проверьте подключение и запустите программу снова{Style.RESET_ALL}")
                    raise ConnectionError(f"{Fore.YELLOW}Нет подключения к интернету{Style.RESET_ALL}")
                elif error_type == "timeout":
                    print("Таймаут при проверке токена. Сервер Яндекс Диска не отвечает")
                    print("Попробуйте позже или проверьте соединение")
                    raise TimeoutError(f"{Fore.YELLOW}Превышено время ожидания{Style.RESET_ALL}")
                else:
                    print(f"Ошибка при проверке токена: {error_type}")
                    raise ConnectionError(f"{Fore.YELLOW}Ошибка соединения с Яндекс Диском{Style.RESET_ALL}")

        # Если файла нет, запрашиваем:
        print("\nПолучение токена Яндекс Диска")
        print("1. Перейдите на https://yandex.ru/dev/disk/poligon/")
        print("2. Нажмите 'Получить OAuth-токен'")
        print("3. Скопируйте полученный токен")
        while True:
            token = input("4. Введите токен Яндекс Диска: ").strip()

            if not token:
                raise ValueError(f"{Fore.YELLOW}Токен не может быть пустым!{Style.RESET_ALL}")

            print("Проверка токена...")
            is_valid, error_type = cls._validate_token(token)

            if is_valid:
                print(f"{Fore.GREEN}✅ Токен действителен!{Style.RESET_ALL}")
                break
            else:
                # Разные сообщения для разных ошибок:
                if error_type == "invalid":
                    print(f"{Fore.RED}Токен недействителен! Проверьте правильность ввода.{Style.RESET_ALL}")
                    print("Убедитесь, что вы скопировали полный токен с Полигона")
                elif error_type == "network":
                    print(f"{Fore.YELLOW}Нет соединения с интернетом!{Style.RESET_ALL}")
                    print("Проверьте подключение и попробуйте снова")
                elif error_type == "timeout":
                    print(f"{Fore.YELLOW}Превышено время ожидания ответа от сервера!{Style.RESET_ALL}")
                    print("Проверьте соединение или попробуйте позже")
                elif error_type == "encoding":
                    print(f"{Fore.RED}Токен содержит недопустимые символы!{Style.RESET_ALL}")
                    print("Токен должен состоять только из латинских букв, цифр и символов '_', '-', '.'")
                else:
                    print(f"{Fore.YELLOW}Ошибка проверки токена: {error_type}{Style.RESET_ALL}")

                retry = input("\nПопробовать еще раз? (y/n): ").lower().strip()
                if retry not in 'y':
                    raise ValueError(f"{Fore.YELLOW}Выход: не удалось получить валидный токен{Style.RESET_ALL}")

        # Предлагаем сохранить
        save = input("Сохранить токен для следующих запусков? (y/n): ").lower().strip()
        save = save.replace('\t', '').replace(' ', '')
        if save == 'y':
            try:
                set_key(str(cls.ENV_PATH), "YANDEX_TOKEN", token)
                print(f"{Fore.GREEN}✅ Токен сохранен в {cls.ENV_PATH}{Style.RESET_ALL}")
                print("Файл с сохраненным токеном .env находится в .gitignore и не будет отправлен в репозиторий")
                cls.YANDEX_TOKEN = token
            except Exception as e:
                print(f"{Fore.YELLOW}Не удалось сохранить токен: {e}{Style.RESET_ALL}")
                print("Токен будет использован только в текущей сессии")
        else:
            cls.YANDEX_TOKEN = token

        return token
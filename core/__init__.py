"""
Ядро приложения - основные клиенты для работы с API:
1) CatAPIClient
2) YandexDiskClient

"""

from .cat_api_client import CatAPIClient
from .yandex_disk_client import YandexDiskClient

__all__ = ['CatAPIClient', 'YandexDiskClient']
# Cat Backup to Yandex Disk 🐱

Программа для резервного копирования картинок кошек с сайта cataas.com на Яндекс Диск.

## Возможности

- Получение картинок кошек с текстом через API cataas.com
- Автоматическая загрузка на Яндекс Диск в новую папку "PYAPI-146"
- Отслеживание загрузки картинок через прогресс-бар
- Сохранение информации о загруженных файлах в отчет JSON (upload_info) с датой и временем отчета

## Инструкция по запуску проекта

**1. Установите Python**

Убедитесь, что у вас установлен Python 3.8+

```bash
python --version
```
Если Python не установлен: https://www.python.org/downloads/

**2. Клонируйте репозиторий:**
```bash
git clone git@github.com:oxana-dev/cat-images-backup.git
cd cat-images-backup
```

**3. Создайте и активируйте виртуальное окружение (по желанию):**

Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**4. Установите зависимости:**
```bash
pip install -r requirements.txt
```

**5. Настройте токен Яндекс.Диска**
```bash
# Скопируйте файл-пример
cp .env.example .env        # macOS/Linux
copy .env.example .env      # Windows
```

**6. Получите токен Яндекс Диска на [Полигоне](https://yandex.ru/dev/disk/poligon/)**

**7. Вставьте токен в файл `.env`**
Откройте файл .env в любом текстовом редакторе и замените your_token_here на ваш токен:
```bash
YANDEX_TOKEN=y0_AgAAAAABXk3QA...
```

**8. Запустите программу:**
```bash
python main.py
```
**9. Введите текст для картинок (через запятую)**


## Пример работы
```text
Введите текст для картинок (через запятую): hello, cute cat, fun
Проверка токена из переменной окружения...
✅ Токен загружен из переменной окружения

Начинаем резервное копирование...
Получено картинок: 3 из 3
✅ Папка 'PYAPI-146' успешно создана

Загрузка на Яндекс Диск: 100%|██████████| 3/3 [00:05<00:00,  2.13s/файл]

✅ Отчет сохранен в ...reports/upload_info_YYYY-MM-DD_HH-MM-SS.json
```
## Требования
- Python 3.8+ (проверено на 3.14)
- **Зависимости**: все необходимые библиотеки указаны в `requirements.txt`

## Лицензия
MIT License - подробнее в файле [license](license.txt)

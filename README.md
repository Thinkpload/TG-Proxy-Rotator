# TG-Proxy-Rotator

Автоматическая ротация MTProto-прокси для Telegram на Windows.

Программа загружает списки публичных MTProto-прокси, проверяет их доступность из вашей сети, выбирает рабочий и подключает его в Telegram через GUI-автоматизацию. Ротация повторяется каждые 12 часов.

## Для кого

Пользователи Windows, которым нужен стабильный доступ к Telegram в регионах с ограниченным интернетом.

## Как это работает

1. Загружает прокси-листы из нескольких публичных GitHub-репозиториев.
2. Параллельно проверяет TCP-доступность каждого прокси (50 потоков, таймаут 2.5 с).
3. Перебирает рабочие прокси — открывает `tg://proxy?...` ссылку через Windows Shell.
4. Через `pywinauto` находит диалог подтверждения в Telegram, читает статус («Available» / «Not Available»), нажимает «Connect» только для доступных прокси.
5. После успешного подключения уходит в фон и повторяет через 12 часов.
6. Список прокси кэшируется локально в `%LOCALAPPDATA%\TG-Proxy-Rotator\proxies_cache.txt` — при недоступности источников используется кэш.

## Требования

- Windows 10/11
- Python 3.10+
- Telegram Desktop (должен быть открыт)

## Установка и запуск

```bat
git clone https://github.com/<your-username>/TG-Proxy-Rotator.git
cd TG-Proxy-Rotator
pip install -r requirements.txt
python tg_proxy_rotator.py
```

## Сборка в .exe

```bat
build.bat
```

Готовый файл: `dist\TG-Proxy-Rotator.exe` — запускается без Python.

## Настройки (в коде)

| Константа | По умолчанию | Описание |
|---|---|---|
| `PROXY_CHECK_TIMEOUT` | 2.5 с | Таймаут TCP-проверки прокси |
| `PROXY_CHECK_WORKERS` | 50 | Параллельных потоков проверки |
| `MAX_CHECKED_PROXIES` | 200 | Максимум прокси для проверки за раз |
| `MAX_RETRIES` | 10 | Попыток подключения за один цикл |
| `CONNECT_BUTTON_TIMEOUT` | 15 с | Ожидание диалога Telegram |
| `STATUS_WAIT_SECONDS` | 6 с | Ожидание статуса прокси в диалоге |

## Зависимости

| Пакет | Назначение |
|---|---|
| `requests` | Загрузка прокси-листов |
| `schedule` | Планировщик ротации |
| `pywinauto` | Автоматизация GUI Telegram |
| `pyinstaller` | Сборка .exe |

## Источники прокси

- [SoliSpirit/mtproto](https://github.com/SoliSpirit/mtproto)
- [Grim1313/mtproto-for-telegram](https://github.com/Grim1313/mtproto-for-telegram)
- [ALIILAPRO/MTProtoProxy](https://github.com/ALIILAPRO/MTProtoProxy)

## Ограничения

- Работает только на Windows (использует `pywinauto` и Windows Shell).
- Telegram Desktop должен быть запущен и не свёрнут в трей при первом подключении.
- IP-прокси (без доменного имени) исключаются автоматически — они чаще всего недоступны из РФ.

## Лицензия

MIT

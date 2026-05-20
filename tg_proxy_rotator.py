import requests
import random
import subprocess
import time
import schedule
import sys
import threading
from pywinauto import Desktop
from pywinauto.findwindows import ElementNotFoundError

PROXY_SOURCES = [
    "https://raw.githubusercontent.com/SoliSpirit/mtproto/master/all_proxies.txt",
    "https://raw.githubusercontent.com/mheidari98/.proxy/main/all",
    "https://raw.githubusercontent.com/r3633/proxy/main/mtproto.txt",
]
MAX_RETRIES = 10
CONNECT_BUTTON_TIMEOUT = 8


def fetch_proxies() -> list[str]:
    all_proxies: list[str] = []
    for url in PROXY_SOURCES:
        try:
            print(f"Источник: {url}")
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            found = [
                line.strip()
                for line in r.text.splitlines()
                if line.strip().startswith("tg://proxy")
            ]
            print(f"  → {len(found)} прокси")
            all_proxies.extend(found)
        except Exception as e:
            print(f"  → ошибка: {e}")
    seen = set()
    unique = []
    for p in all_proxies:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    print(f"Итого уникальных: {len(unique)}")
    if not unique:
        raise RuntimeError("Не удалось получить прокси ни из одного источника")
    return unique


def open_proxy_link(proxy_url: str):
    """Открывает tg:// ссылку через Windows Shell"""
    subprocess.Popen(
        ["powershell", "-Command", f'Start-Process "{proxy_url}"'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def click_connect_in_telegram(timeout: int = CONNECT_BUTTON_TIMEOUT) -> bool:
    """
    Ищет диалог подтверждения прокси в Telegram Desktop
    и нажимает кнопку подключения (Connect / Подключиться).
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            windows = Desktop(backend="uia").windows(title_re=".*Telegram.*")
            for win in windows:
                try:
                    for btn_title in ["Connect", "Подключиться", "CONNECT"]:
                        try:
                            btn = win.child_window(title=btn_title, control_type="Button")
                            if btn.exists(timeout=0.5):
                                btn.click_input()
                                print(f"Нажата кнопка «{btn_title}»")
                                return True
                        except Exception:
                            continue
                except Exception:
                    continue
        except Exception:
            pass
        time.sleep(0.5)

    print("Диалог подтверждения не найден")
    return False


def rotate_proxy():
    print("\n" + "=" * 50)
    print("Обновляю прокси для Telegram...")

    try:
        proxies = fetch_proxies()
    except Exception as e:
        print(f"Ошибка загрузки: {e}")
        return

    random.shuffle(proxies)

    for i, proxy in enumerate(proxies[:MAX_RETRIES], 1):
        print(f"\nПопытка {i}/{MAX_RETRIES}: {proxy}")
        open_proxy_link(proxy)

        if click_connect_in_telegram():
            print("Прокси успешно активирован!")
            return

        time.sleep(1)

    print("Не удалось активировать ни один прокси")


def run_scheduler():
    """Запускает ротацию каждые 12 часов"""
    schedule.every(12).hours.do(rotate_proxy)
    print("Планировщик запущен. Ротация каждые 12 часов.")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    # Первый запуск — сразу
    rotate_proxy()

    # Дальше — по расписанию в фоне
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()

    print("\nПрограмма работает в фоне. Нажмите Ctrl+C для выхода.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nВыход.")
        sys.exit(0)

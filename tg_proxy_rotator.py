import requests
import random
import subprocess
import time
import schedule
import sys
import os
import socket
import threading
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from pywinauto import Desktop
from pywinauto.findwindows import ElementNotFoundError

PROXY_CHECK_TIMEOUT = 2.5
PROXY_CHECK_WORKERS = 50
MAX_CHECKED_PROXIES = 200

PROXY_SOURCES = [
    "https://cdn.jsdelivr.net/gh/SoliSpirit/mtproto@master/all_proxies.txt",
    "https://cdn.jsdelivr.net/gh/Grim1313/mtproto-for-telegram@master/all_proxies.txt",
    "https://cdn.jsdelivr.net/gh/ALIILAPRO/MTProtoProxy@main/mtproto.txt",
    "https://gcore.jsdelivr.net/gh/SoliSpirit/mtproto@master/all_proxies.txt",
    "https://raw.githubusercontent.com/SoliSpirit/mtproto/master/all_proxies.txt",
    "https://raw.githubusercontent.com/Grim1313/mtproto-for-telegram/master/all_proxies.txt",
    "https://raw.githubusercontent.com/ALIILAPRO/MTProtoProxy/main/mtproto.txt",
]
MAX_RETRIES = 10
CONNECT_BUTTON_TIMEOUT = 15
REQUEST_TIMEOUT = 15
REQUEST_RETRIES = 2
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "TG-Proxy-Rotator"
CACHE_FILE = CACHE_DIR / "proxies_cache.txt"


def normalize_proxy_url(url: str) -> str | None:
    """Приводит https://t.me/proxy?... к tg://proxy?... формату."""
    url = url.strip()
    if url.startswith("tg://proxy"):
        return url
    if url.startswith("https://t.me/proxy?"):
        return "tg://proxy?" + url.split("?", 1)[1]
    return None


def fetch_url_with_retry(url: str) -> str | None:
    headers = {"User-Agent": USER_AGENT}
    for attempt in range(1, REQUEST_RETRIES + 1):
        try:
            r = requests.get(url, timeout=REQUEST_TIMEOUT, headers=headers)
            r.raise_for_status()
            return r.text
        except Exception as e:
            print(f"  попытка {attempt}/{REQUEST_RETRIES}: {type(e).__name__}")
            if attempt < REQUEST_RETRIES:
                time.sleep(2)
    return None


def save_cache(proxies: list[str]):
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text("\n".join(proxies), encoding="utf-8")
    except Exception as e:
        print(f"Кэш не сохранён: {e}")


def load_cache() -> list[str]:
    try:
        if CACHE_FILE.exists():
            return [l for l in CACHE_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
    except Exception as e:
        print(f"Ошибка чтения кэша: {e}")
    return []


def fetch_proxies() -> list[str]:
    all_proxies: list[str] = []
    for url in PROXY_SOURCES:
        print(f"Источник: {url}")
        text = fetch_url_with_retry(url)
        if text is None:
            print(f"  → недоступен")
            continue
        found = []
        for line in text.splitlines():
            normalized = normalize_proxy_url(line)
            if normalized:
                found.append(normalized)
        print(f"  → {len(found)} прокси")
        all_proxies.extend(found)
        if len(all_proxies) >= 50:
            break

    seen = set()
    unique = []
    for p in all_proxies:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    print(f"Итого уникальных: {len(unique)}")

    if unique:
        save_cache(unique)
        return unique

    cached = load_cache()
    if cached:
        print(f"Использую локальный кэш: {len(cached)} прокси")
        return cached

    raise RuntimeError("Не удалось получить прокси (все источники недоступны и кэш пуст)")


def parse_host_port(proxy_url: str) -> tuple[str, int] | None:
    try:
        q = parse_qs(urlparse(proxy_url).query)
        server = q.get("server", [None])[0]
        port = q.get("port", [None])[0]
        if server and port:
            return server, int(port)
    except Exception:
        pass
    return None


def check_proxy_alive(proxy_url: str) -> bool:
    hp = parse_host_port(proxy_url)
    if not hp:
        return False
    host, port = hp
    try:
        with socket.create_connection((host, port), timeout=PROXY_CHECK_TIMEOUT):
            return True
    except Exception:
        return False


def filter_alive_proxies(proxies: list[str]) -> list[str]:
    candidates = proxies[:MAX_CHECKED_PROXIES]
    print(f"Проверяю доступность {len(candidates)} прокси из РФ...")
    alive: list[str] = []
    with ThreadPoolExecutor(max_workers=PROXY_CHECK_WORKERS) as ex:
        futures = {ex.submit(check_proxy_alive, p): p for p in candidates}
        for fut in as_completed(futures):
            if fut.result():
                alive.append(futures[fut])
    print(f"Живых: {len(alive)} из {len(candidates)}")
    return alive


def open_proxy_link(proxy_url: str):
    """Открывает tg:// ссылку через Windows Shell"""
    subprocess.Popen(
        ["powershell", "-Command", f'Start-Process "{proxy_url}"'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


BUTTON_TITLES = [
    "Connect Proxy", "CONNECT PROXY", "Connect proxy",
    "Подключить прокси", "ПОДКЛЮЧИТЬ ПРОКСИ",
    "Connect", "Подключиться", "CONNECT",
]


def click_connect_in_telegram(timeout: int = CONNECT_BUTTON_TIMEOUT) -> bool:
    """
    Ищет кнопку подключения прокси среди всех окон рабочего стола.
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            desktop = Desktop(backend="uia")
            windows = list(desktop.windows())
            for win in windows:
                try:
                    title = win.window_text() or ""
                except Exception:
                    title = ""
                for btn_title in BUTTON_TITLES:
                    try:
                        btn = win.child_window(title=btn_title, control_type="Button")
                        if btn.exists(timeout=0.2):
                            btn.click_input()
                            print(f"Нажата «{btn_title}» (окно: «{title}»)")
                            return True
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
    alive = filter_alive_proxies(proxies)
    if not alive:
        print("Все прокси недоступны из вашей сети")
        return
    random.shuffle(alive)

    for i, proxy in enumerate(alive[:MAX_RETRIES], 1):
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

import concurrent.futures
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# ==============================================================================
# ⚙️ ОБЛАСТЬ НАСТРОЙКИ: ВПИШИТЕ ВАШИ АДРЕСА И ПАРАМЕТРЫ НАГРУЗКИ
# ==============================================================================
TARGET_URLS = [
    "http://YOUR_IP:PORT/",
    # Добавляйте свои URL-адреса через запятую:
    # "https://example.com",
]

# Количество одновременно работающих браузеров (каждый браузер — отдельный поток/процесс).
# Увеличивайте это число, чтобы дать более высокую нагрузку на CPU и ОЗУ.
NUM_THREADS = 15

# Режим работы браузера:
# True  — браузеры работают скрыто в фоне (меньше нагрузки на GPU, больше на CPU/RAM).
# False — окна браузеров открываются на экране (выше нагрузка на GPU и систему в целом).
HEADLESS_MODE = True
# ==============================================================================


def load_site_worker(thread_id, url):
    """Рабочая функция: запускает экземпляр Chrome и непрерывно перезагружает сайт."""
    chrome_options = Options()
    
    if HEADLESS_MODE:
        chrome_options.add_argument("--headless=new")
    
    # Настройки для обеспечения полной подгрузки контента
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    print(f"[Поток {thread_id}] Запуск браузера для адреса: {url}")
    driver = None
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.set_window_size(1920, 1080)
        
        while True:
            # Загрузка страницы
            driver.get(url)
            
            # Прокрутка страницы вниз и вверх для инициализации тяжелых скриптов и lazy-load медиа
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(0.5)
            driver.execute_script("window.scrollTo(0, 0);")
            
            print(f"[Поток {thread_id}] Страница полностью подгружена: {url}")
            
    except Exception as e:
        print(f"[Поток {thread_id}] Ошибка: {e}")
    finally:
        if driver:
            driver.quit()

def main():
    print("=== Запуск стресс-теста ПК через браузерные потоки ===")
    print("Для остановки теста нажмите Ctrl+C в консоли.\n")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
        futures = []
        for i in range(NUM_THREADS):
            # Распределяем URL из списка по потокам
            target_url = TARGET_URLS[i % len(TARGET_URLS)]
            futures.append(executor.submit(load_site_worker, i + 1, target_url))
        
        try:
            for future in concurrent.futures.as_completed(futures):
                future.result()
        except KeyboardInterrupt:
            print("\nТест остановлен пользователем.")

if __name__ == "__main__":
    main()
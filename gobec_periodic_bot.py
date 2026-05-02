import asyncio
import random
import time
import os
import urllib.request
from datetime import datetime, timedelta
from playwright.async_api import async_playwright

# ================= НАСТРОЙКИ СКРИПТА =================
ORDERS_PER_HOUR = 6  # Сколько случайных заказов делать за каждый час
FIRST_ORDER_DELAY_MINUTES = (
    0  # Через сколько минут сделать первый заказ при запуске (0 = сразу)
)
HEADLESS_MODE = False  # True (браузер скрыт, фон), False (открывать окно браузера, чтобы всё видеть)

# Настройка прокси
USE_PROXIES = True  # Включите для безопасности
ALLOW_IP_FALLBACK = False  # Если True, при 3 неудачных попытках с прокси бот сделает заказ с вашего родного IP. Если False - бот просто отменит заказ, чтобы не спалить ваш реальный IP.
PROXY_FILE = "proxies.txt"
proxies_list = []


def load_proxies():
    global proxies_list
    if USE_PROXIES:
        if os.path.exists(PROXY_FILE):
            with open(PROXY_FILE, "r") as f:
                # Читаем все строки и нормализуем формат, если нужно
                # Ожидается формат http://login:pass@ip:port
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    # Если пользователь случайно вставил ip:port:login:pass
                    if not (
                        line.startswith("http://")
                        or line.startswith("https://")
                        or line.startswith("socks5://")
                    ):
                        if line.count(":") == 3:
                            parts = line.split(":")
                            ip, port, login, password = (
                                parts[0],
                                parts[1],
                                parts[2],
                                parts[3],
                            )
                            line = f"http://{login}:{password}@{ip}:{port}"
                        else:
                            line = f"http://{line}"

                    proxies_list.append(line)

        if not proxies_list:
            print(
                f"❌ Файл {PROXY_FILE} пустой или отсутствует! Вы просили строгую работу через приватные прокси."
            )
            print(f"❌ ОСТАНОВКА СКРИПТА: ПРОКСИ ИСЧЕРПАНЫ ИЛИ НЕ НАЙДЕНЫ.")
            exit(1)


def parse_proxy_to_dict(proxy_str):
    if not proxy_str:
        return None
    # http://login:pass@ip:port -> server=http://ip:port, username=login, password=pass
    if "@" in proxy_str and "://" in proxy_str:
        protocol, auth_and_ip = proxy_str.split("://", 1)
        auth, ip_port = auth_and_ip.split("@", 1)
        if ":" in auth:
            login, password = auth.split(":", 1)
            return {
                "server": f"{protocol}://{ip_port}",
                "username": login,
                "password": password,
            }
    return {"server": proxy_str}


load_proxies()

# Список реалистичных устройств для Playwright
PLAYWRIGHT_DEVICES = [
    "Desktop Chrome",
    "Desktop Edge",
    "Desktop Firefox",
    "Desktop Safari",
    "iPhone 13",
    "iPhone 13 Pro Max",
    "Pixel 5",
    "Pixel 7",
    "Galaxy S9+",
]

restaurants = [
    "https://gonec-eda.ru/store/blinnaya/",
    "https://gonec-eda.ru/store/lastellata/",
    "https://gonec-eda.ru/store/gus-lg/",
    "https://gonec-eda.ru/store/caramel/",
    "https://gonec-eda.ru/store/shaurmapobratski/",
    "https://gonec-eda.ru/store/papa_grill/",
    "https://gonec-eda.ru/store/street-food/",
    "https://gonec-eda.ru/store/osetinskie_pirohi/",
    "https://gonec-eda.ru/store/garazh/",
    "https://gonec-eda.ru/store/pion/",
    "https://gonec-eda.ru/store/mc-dak/",
    "https://gonec-eda.ru/store/kavkazskiy-dvor/",
    "https://gonec-eda.ru/store/grizly-roll/",
    "https://gonec-eda.ru/store/dzhervezh/",
    "https://gonec-eda.ru/store/lfc/",
    "https://gonec-eda.ru/store/shashlyk_life/",
    "https://gonec-eda.ru/store/premiumshaurma/",
    "https://gonec-eda.ru/store/panorama/",
    "https://gonec-eda.ru/store/macintosh/",
    "https://gonec-eda.ru/store/barbecue_lg/",
    "https://gonec-eda.ru/store/choli/",
    "https://gonec-eda.ru/store/planb/",
    "https://gonec-eda.ru/store/cheburek-mi/",
    "https://gonec-eda.ru/store/u-parovoza/",
    "https://gonec-eda.ru/store/mansion/",
    "https://gonec-eda.ru/store/shaurma_club/",
    "https://gonec-eda.ru/store/buton/",
    "https://gonec-eda.ru/store/dastarkhan/",
    "https://gonec-eda.ru/store/7morey_product/",
    "https://gonec-eda.ru/store/dezhavyu/",
    "https://gonec-eda.ru/store/dom-tsvetov/",
    "https://gonec-eda.ru/store/myata/",
    "https://gonec-eda.ru/store/marrakesh/",
    "https://gonec-eda.ru/store/olivia/",
    "https://gonec-eda.ru/store/fabrikakofe/",
    "https://gonec-eda.ru/store/yen-hookah/",
    "https://gonec-eda.ru/store/zooland/",
    "https://gonec-eda.ru/store/dve_palki/",
    "https://gonec-eda.ru/store/two-lions/",
    "https://gonec-eda.ru/store/chelsea/",
    "https://gonec-eda.ru/store/prosto-tsvety/",
    "https://gonec-eda.ru/store/myasnoy_ceh/",
]

lugansk_streets = [
    "улица Советская",
    "улица Оборонная",
    "улица Коцюбинского",
    "улица Челюскинцев",
    "улица Артема",
    "улица Фрунзе",
    "улица Луначарского",
    "улица Шевченко",
    "улица Карла Маркса",
    "улица Ленина",
    "площадь Героев ВОВ",
    "квартал Волкова",
    "квартал Ватутина",
    "квартал Гаевого",
    "квартал Мирный",
    "квартал Заречный",
    "квартал Ольховский",
    "квартал Степной",
    "квартал Южный",
    "квартал Дзержинского",
    "улица Буденного",
    "улица Возрождения",
    "улица Ломоносова",
    "улица Херсонская",
    "проспект Курчатова",
    "улица Андрея Линёва",
    "улица 16-я Линия",
]


# Список самых популярных современных русских имен
COMMON_FIRST_NAMES = [
    "Александр",
    "Максим",
    "Иван",
    "Артем",
    "Дмитрий",
    "Илья",
    "Михаил",
    "Даниил",
    "Егор",
    "Андрей",
    "Анна",
    "Мария",
    "Елена",
    "Дарья",
    "Алина",
    "Ирина",
    "Екатерина",
    "Анастасия",
    "Ольга",
    "Наталья",
    "Сергей",
    "Алексей",
    "Владимир",
    "Евгений",
    "Денис",
    "Павел",
    "Игорь",
    "Виктор",
    "Роман",
    "Николай",
    "Татьяна",
    "Светлана",
    "Марина",
    "Юлия",
    "Виктория",
    "Надежда",
    "Ксения",
    "Валерия",
    "Александра",
]

COMMON_LAST_NAMES = [
    "Иванов",
    "Смирнов",
    "Кузнецов",
    "Попов",
    "Васильев",
    "Петров",
    "Соколов",
    "Михайлов",
    "Новиков",
    "Федоров",
    "Морозов",
    "Волков",
    "Алексеев",
    "Лебедев",
    "Семенов",
    "Егоров",
    "Павлов",
    "Козлов",
    "Степанов",
    "Николаев",
    "Орлов",
    "Андреев",
    "Макаров",
    "Никитин",
    "Захаров",
    "Зайцев",
    "Соловьев",
    "Борисов",
    "Яковлев",
    "Григорьев",
    "Иванова",
    "Смирнова",
    "Кузнецова",
    "Попова",
    "Васильева",
    "Петрова",
    "Соколова",
    "Михайлова",
    "Новикова",
    "Федорова",
]


def gen_phone():
    tail = "".join(str(random.randint(0, 9)) for _ in range(7))
    return f"959{tail}"


async def attempt_order(
    playwright,
    url,
    order_idx,
    first_name,
    last_name,
    telegram,
    address,
    apt_suffix,
    phone,
    use_proxy=True,
):
    """Попытка оформить заказ с одним случайным устройством и прокси"""
    # Выбираем случайное устройство
    device_name = random.choice(PLAYWRIGHT_DEVICES)
    device_config = playwright.devices[device_name]

    proxy_str = (
        random.choice(proxies_list)
        if proxies_list and USE_PROXIES and use_proxy
        else None
    )
    proxy_cfg = parse_proxy_to_dict(proxy_str)

    # Стелс-аргументы
    browser_args = [
        "--disable-blink-features=AutomationControlled",
        "--disable-infobars",
    ]

    browser = await playwright.chromium.launch(
        headless=HEADLESS_MODE, args=browser_args
    )

    # Применяем конфигурацию реального устройства (подставляет правильный User-Agent, Touch, Разрешение экрана и т.д.)
    context = await browser.new_context(
        **device_config,
        proxy=proxy_cfg,
        java_script_enabled=True,
        bypass_csp=True,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )

    # Подделка отпечатков браузера
    stealth_js = """
    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
    Object.defineProperty(navigator, 'languages', {get: () => ['ru-RU', 'ru', 'en-US', 'en']});
    Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
    """
    await context.add_init_script(stealth_js)

    page = await context.new_page()

    try:
        # Сначала проверим, какой IP мы используем, чтобы убедиться, что прокси работает
        current_ip = "Неизвестен"
        ip_checkers = [
            "https://api.ipify.org",
            "https://icanhazip.com",
            "https://ifconfig.me/ip",
            "https://eth0.me",
        ]
        for checker in ip_checkers:
            try:
                ip_resp = await page.request.get(checker, timeout=5000)
                if ip_resp.ok:
                    current_ip = await ip_resp.text()
                    current_ip = current_ip.strip()
                    break
            except:
                continue

        if current_ip != "Неизвестен":
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] 🕵️  Попытка {order_idx} | Текущий IP: {current_ip} | Эмуляция: {device_name}"
            )
        else:
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] 🕵️  Попытка {order_idx} | Не удалось проверить IP | Эмуляция: {device_name}"
            )

        url = random.choice(restaurants)
        await page.goto(url, wait_until="domcontentloaded", timeout=40000)
        await asyncio.sleep(2)

        items_to_add = random.randint(1, 4)
        items_added = 0

        for _ in range(items_to_add):
            categories = page.locator(".category-item")
            count_cat = await categories.count()
            if count_cat > 0:
                cat = categories.nth(random.randint(0, count_cat - 1))
                await cat.scroll_into_view_if_needed()
                await cat.click(timeout=15000)
                await asyncio.sleep(random.uniform(1.5, 3.0))

            buttons = page.locator("text=Добавить")
            count = await buttons.count()
            if count == 0:
                continue

            button = buttons.nth(random.randint(0, count - 1))
            await button.evaluate("el => el.click()")
            items_added += 1
            await asyncio.sleep(random.uniform(1.5, 3.0))

        if items_added == 0:
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] [{order_idx}] Не удалось добавить товары в {url}"
            )
            return False

        await page.goto(
            "https://gonec-eda.ru/checkout/",
            wait_until="domcontentloaded",
            timeout=40000,
        )

        await page.wait_for_selector('input[name="billing_first_name"]', timeout=20000)

        # Человеческий ввод (с задержками между нажатиями клавиш)
        await asyncio.sleep(random.uniform(1.0, 2.5))
        await page.locator('input[name="billing_first_name"]').press_sequentially(
            first_name, delay=random.randint(50, 150)
        )
        await asyncio.sleep(random.uniform(0.3, 1.0))

        if last_name:
            await page.locator('input[name="billing_last_name"]').press_sequentially(
                last_name, delay=random.randint(50, 150)
            )
            await asyncio.sleep(random.uniform(0.3, 1.0))

        # Ввод адреса с использованием автодополнения (Google Autocomplete)
        await page.locator('input[name="billing_address_1"]').press_sequentially(
            address, delay=random.randint(50, 100)
        )
        await asyncio.sleep(1.5)  # Ждем появления подсказок

        try:
            # Ожидаем появление подсказки
            suggestions = page.locator(".pac-item")
            if await suggestions.count() > 0:
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] [{order_idx}] Выбираю адрес из списка..."
                )
                await suggestions.first.click()
                await asyncio.sleep(1)
            else:
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] [{order_idx}] Подсказки не найдены, продолжаем..."
                )
        except:
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] [{order_idx}] Ошибка при выборе адреса из списка"
            )

        # Если есть квартира, дописываем её после выбора основного адреса
        if apt_suffix:
            current_addr = await page.locator(
                'input[name="billing_address_1"]'
            ).input_value()
            await page.locator('input[name="billing_address_1"]').fill(
                f"{current_addr}, {apt_suffix}"
            )
            await asyncio.sleep(0.5)

        await asyncio.sleep(random.uniform(0.3, 1.0))

        # Используем fill вместо press_sequentially для телефона, чтобы очистить поле (т.к. на сайте может быть +7)
        await page.locator('input[name="billing_phone"]').fill(phone)
        await asyncio.sleep(random.uniform(0.3, 1.0))

        if telegram:
            try:
                await page.locator('input[name="telegram"]').press_sequentially(
                    telegram, delay=random.randint(50, 150)
                )
            except:
                pass

        await asyncio.sleep(random.uniform(1.0, 3.0))

        await page.locator('text="Перевод на карту"').first.evaluate("el => el.click()")
        await asyncio.sleep(1)

        place_order_btn = page.locator("#place_order")
        if await place_order_btn.count() > 0:
            await place_order_btn.evaluate("el => el.click()")
        else:
            await page.locator('text="Подтвердить заказ"').first.evaluate(
                "el => el.click()"
            )

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] ⏳ Кнопка нажата, ожидаем 15 секунд для обработки заказов..."
        )
        await asyncio.sleep(15)

        await page.wait_for_selector('text="Заказ оформлен успешно!"', timeout=60000)

        # Пытаемся вытащить номер заказа
        actual_order_number = "Неизвестно"
        try:
            # 1 способ: из URL (обычно там есть ID заказа после order-received/)
            current_url = page.url
            if "order-received/" in current_url:
                actual_order_number = current_url.split("order-received/")[1].split(
                    "/"
                )[0]

            # 2 способ: со страницы, если URL другой
            if actual_order_number == "Неизвестно":
                order_elems = page.locator(
                    "li.order strong, .woocommerce-order-overview__order strong"
                )
                if await order_elems.count() > 0:
                    actual_order_number = await order_elems.first.inner_text()
        except:
            pass

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] ✅ [УСПЕХ] Заказ {order_idx} оформлен ({url}) | IP: {current_ip if 'current_ip' in locals() else 'Неизвестен'}"
        )
        print(f" ---> Фактический номер заказа: {actual_order_number}")
        print(f" ---> Имя: {first_name} {last_name}")
        print(f" ---> Адрес: {address}")
        print(f" ---> Телефон: {phone}")
        print(f" ---> Telegram: {telegram}")
        return True

    except Exception as e:
        safe_url = url.split("/")[-2] if "/" in url else "error"
        err_msg = str(e).splitlines()[0]
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] [ОШИБКА {order_idx}] в {safe_url}: {err_msg} (Эмуляция: {device_name}, IP: {current_ip if 'current_ip' in locals() else 'Неизвестен'})"
        )
        return False
    finally:
        try:
            if "browser" in locals():
                await browser.close()
        except:
            pass


async def run_single_order(playwright, order_idx):
    """Обертка для запуска заказа, которая повторяет попытки в случае сбоев (например, мертвых прокси)"""
    url = random.choice(restaurants)

    # Генерация данных 1 раз для всех попыток
    first_name = random.choice(COMMON_FIRST_NAMES)
    last_name = ""
    telegram = ""
    rand_val = random.randint(1, 10)
    if rand_val == 1:
        last_name = random.choice(COMMON_LAST_NAMES)
    elif rand_val == 2:
        telegram = f"@{first_name.lower()}{random.randint(10, 9999)}"
    elif rand_val == 3:
        last_name = random.choice(COMMON_LAST_NAMES)
        telegram = f"@{last_name.lower()}_{random.randint(10, 9999)}"

    address = f"Луганск, {random.choice(lugansk_streets)}, {random.randint(1, 100)}"
    apt_suffix = ""
    if random.random() > 0.5:
        apt_suffix = f"кв. {random.randint(1, 150)}"
    phone = gen_phone()

    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        if attempt > 1:
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] [Попытка {attempt}/{max_attempts}] Пробуем снова..."
            )
            await asyncio.sleep(random.uniform(2.0, 5.0))

        # На последней попытке отключаем прокси для гарантии успеха, ТОЛЬКО если разрешено
        use_proxy_this_time = True
        if attempt == max_attempts and USE_PROXIES:
            if ALLOW_IP_FALLBACK:
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ Прокси подводят. Последняя попытка делается напрямую со своего IP."
                )
                use_proxy_this_time = False
            else:
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] 🛡️ Прокси подводят, но ALLOW_IP_FALLBACK=False. Продолжаем скрываться за прокси."
                )
                use_proxy_this_time = True

        success = await attempt_order(
            playwright,
            url,
            order_idx,
            first_name,
            last_name,
            telegram,
            address,
            apt_suffix,
            phone,
            use_proxy=use_proxy_this_time,
        )
        if success:
            return True

    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] ❌ Заказ {order_idx} не удался после {max_attempts} попыток. Отмена."
    )
    return False


async def verify_proxies_preflight(playwright):
    """Строгая проверка всех прокси перед стартом бота. Если ни один не работает - убиваем бота."""
    global proxies_list
    print("\n🔍 Запускаю жесткий пре-флайт тест купленных прокси...")

    # Получаем наш реальный IP для сравнения
    real_ip = "Неизвестно"
    ip_checkers = [
        "https://api.ipify.org",
        "https://icanhazip.com",
        "https://ifconfig.me/ip",
        "https://eth0.me",
    ]
    for checker in ip_checkers:
        try:
            req = urllib.request.Request(checker)
            resp = urllib.request.urlopen(req, timeout=5)
            real_ip = resp.read().decode("utf-8").strip()
            print(f"Ваш РЕАЛЬНЫЙ (домашний) IP определен через {checker}: {real_ip}")
            break
        except:
            continue
    if real_ip == "Неизвестно":
        print("Не удалось определить домашний IP.")

    working_proxies = []

    for proxy_str in proxies_list:
        print(f"Тестирую прокси: {proxy_str} ...")

        browser = await playwright.chromium.launch(headless=True)
        proxy_cfg = parse_proxy_to_dict(proxy_str)
        context = await browser.new_context(proxy=proxy_cfg, ignore_https_errors=True)
        page = await context.new_page()

        try:
            proxy_ip = "Неизвестно"
            # Делаем запрос к определителю IP
            for checker in ip_checkers:
                try:
                    ip_resp = await page.request.get(checker, timeout=10000)
                    if ip_resp.ok:
                        proxy_ip = await ip_resp.text()
                        proxy_ip = proxy_ip.strip()
                        break
                except:
                    continue

            if proxy_ip != "Неизвестно":
                # Строгая проверка: если IP совпадает с реальным домашним - прокси прозрачный или не работает
                if proxy_ip == real_ip and real_ip != "Неизвестно":
                    print(
                        f"❌ ОШИБКА: Прокси {proxy_str} протекает! Он показал ваш реальный IP {proxy_ip}"
                    )
                else:
                    print(f"✅ Прокси РАБОТАЕТ! IP маскировки: {proxy_ip}")
                    working_proxies.append(proxy_str)
            else:
                # Если все проверщики IP отвалились, попробуем просто зайти на сайт-цель
                print(
                    f"⚠️ Прокси {proxy_str} не смог определить IP, проверяю доступность основного сайта..."
                )
                test_resp = await page.request.get(
                    "https://gonec-eda.ru", timeout=15000
                )
                if test_resp.ok:
                    print(
                        f"✅ Прокси РАБОТАЕТ! Основной сайт загружается (IP не определен, но трафик идет)."
                    )
                    working_proxies.append(proxy_str)
                else:
                    print(
                        f"❌ ОШИБКА: Прокси {proxy_str} ответил ошибкой (IP чекеры недоступны и основной сайт глух)."
                    )
        except Exception as e:
            print(
                f"❌ ОШИБКА: Прокси {proxy_str} мертв (Таймаут/Отказ: {str(e).splitlines()[0]})"
            )
        finally:
            await browser.close()

    if not working_proxies:
        print("\n❌ ОСТАНОВКА СКРИПТА: ВСЕ ПРОКСИ МЕРТВЫ ИЛИ ИСЧЕРПАНЫ.")
        print("Ваш личный IP в опасности. Бот не будет продолжать работу.")
        exit(1)

    print(
        f"\n✅ Пре-флайт пройден. Рабочих прокси: {len(working_proxies)} из {len(proxies_list)}. Начинаю работу!\n"
    )
    # Перезаписываем список только рабочими прокси
    proxies_list = list(working_proxies)


async def main():
    print(
        f"🤖 Запущена КВИНТЭССЕНЦИЯ БОТА (Advanced Stealth + Fake Data + Proxy Auto-Fetcher)."
    )
    if USE_PROXIES and proxies_list:
        print(f"🛡️ Прокси включены. Загружено {len(proxies_list)} прокси.")
    else:
        print(f"⚠️ Прокси ВЫКЛЮЧЕНЫ. Работаем с родного IP.")

    print(
        f"⏳ Настройки: {ORDERS_PER_HOUR} заказа(ов) в час. Первый заказ через: {FIRST_ORDER_DELAY_MINUTES} мин."
    )

    async with async_playwright() as p:

        if USE_PROXIES and proxies_list:
            await verify_proxies_preflight(p)

        # Обработка первоначальной задержки или моментального запуска
        if FIRST_ORDER_DELAY_MINUTES == 0:
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] 🚀 Делаем ПЕРВЫЙ моментальный заказ после запуска..."
            )
            await run_single_order(p, "СТАРТОВЫЙ")
        else:
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] Ожидаем {FIRST_ORDER_DELAY_MINUTES} мин перед самым первым заказом..."
            )
            await asyncio.sleep(FIRST_ORDER_DELAY_MINUTES * 60)
            print(
                f"[{datetime.now().strftime('%H:%M:%S')}] 🚀 Делаем ПЕРВЫЙ стартовый заказ..."
            )
            await run_single_order(p, "СТАРТОВЫЙ")

        # Основной ежечасный цикл
        while True:
            now = datetime.now()

            # Если мы хотим N заказов в час, нужно распределить N случайных временных точек
            if ORDERS_PER_HOUR > 0:
                print(
                    f"\n[{datetime.now().strftime('%H:%M:%S')}] Планирование {ORDERS_PER_HOUR} заказов на текущий час:"
                )

                # Генерируем N случайных минут в текущем часе (от 1 до 58)
                # и сортируем их по возрастанию
                random_minutes = sorted(
                    [random.randint(1, 58) for _ in range(ORDERS_PER_HOUR)]
                )

                target_times = []
                for m in random_minutes:
                    target_time = now.replace(
                        minute=m, second=random.randint(0, 59), microsecond=0
                    )

                    # Если сгенерированное время уже прошло в этом часе,
                    # просто сдвигаем его чуть вперед от "сейчас"
                    if target_time < datetime.now():
                        target_time = datetime.now() + timedelta(
                            minutes=random.randint(1, 5)
                        )
                    target_times.append(target_time)

                # Выводим расписание
                for i, t in enumerate(target_times):
                    print(f"  -> Заказ {i+1} запланирован на {t.strftime('%H:%M:%S')}")
                print("Ожидаем...\n")

                # Выполняем заказы по расписанию
                for i, target_time in enumerate(target_times):
                    wait_seconds = (target_time - datetime.now()).total_seconds()
                    if wait_seconds > 0:
                        await asyncio.sleep(wait_seconds)

                    print(
                        f"[{datetime.now().strftime('%H:%M:%S')}] 🚀 Поехали делать заказ {i+1}/{ORDERS_PER_HOUR}..."
                    )
                    await run_single_order(p, f"{i+1}/{ORDERS_PER_HOUR}")

            # Конец часового цикла - ждем начала следующего часа
            now = datetime.now()
            next_hour = (now + timedelta(hours=1)).replace(
                minute=0, second=0, microsecond=0
            )
            wait_for_next_hour = (next_hour - now).total_seconds()
            print(
                f"\n[{datetime.now().strftime('%H:%M:%S')}] Цикл завершен. Сплю {int(wait_for_next_hour)} сек до следующего часа."
            )
            if wait_for_next_hour > 0:
                await asyncio.sleep(wait_for_next_hour)


if __name__ == "__main__":
    asyncio.run(main())

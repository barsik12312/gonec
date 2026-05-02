import asyncio
import random
from faker import Faker
from playwright.async_api import async_playwright

fake = Faker("ru_RU")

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


def gen_phone():
    tail = "".join(str(random.randint(0, 9)) for _ in range(7))
    return f"959{tail}"


async def run_single_order(playwright):
    browser = await playwright.chromium.launch(headless=False)  # Включаем отображение
    context = await browser.new_context(viewport={"width": 1280, "height": 800})
    page = await context.new_page()

    # Генерация данных
    first_name = fake.first_name()
    last_name = ""
    telegram = ""

    # Логика: 1/5 фамилия, 1/5 телеграм, 1/10 вместе
    rand_val = random.randint(1, 10)
    if rand_val == 1:
        last_name = fake.last_name()  # Только фамилия (10%)
    elif rand_val == 2:
        telegram = f"@{fake.user_name()}"  # Только тг (10%)
    elif rand_val == 3:
        last_name = fake.last_name()  # И то и другое (10%)
        telegram = f"@{fake.user_name()}"

    # Итого: шанс lastName = 20% (1/5), шанс telegram = 20% (1/5).

    address = f"Луганск, {random.choice(lugansk_streets)}, {random.randint(1, 100)}"
    apt_suffix = ""
    if random.random() > 0.5:
        apt_suffix = f"кв. {random.randint(1, 150)}"

    phone = gen_phone()

    try:
        url = random.choice(restaurants)
        print(f"\n[СТАРТ] Идем в {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)

        buttons = page.locator("text=Добавить")
        count = await buttons.count()
        if count == 0:
            print("Товаров нет")
            return

        # Надежный JavaScript клик по кнопке добавления товара
        button = buttons.nth(random.randint(0, count - 1))
        await button.evaluate("el => el.click()")
        print("Товар добавлен в корзину.")

        # Индикатор того, что ajax отработал:
        # либо кнопка "Оформить заказ" появилась в боковой панели
        # либо счетчик корзины обновился
        try:
            await page.wait_for_selector('text="Оформить заказ"', timeout=5000)
            print("Панель корзины открылась!")
            await page.locator('text="Оформить заказ"').first.evaluate(
                "el => el.click()"
            )
            await asyncio.sleep(2)
        except:
            print("Панель не открылась, идем на чекаут напрямую.")
            await page.goto(
                "https://gonec-eda.ru/checkout/", wait_until="domcontentloaded"
            )

        # Ждем загрузки страницы чекаута
        await page.wait_for_selector('input[name="billing_first_name"]', timeout=15000)

        # Заполняем форму (используем правильные ID из WooCommerce: billing_first_name и т.д.)
        print("Заполняем форму...")
        await page.fill('input[name="billing_first_name"]', first_name)
        await page.fill('input[name="billing_last_name"]', last_name)

        # Адрес с автодополнением
        await page.locator('input[name="billing_address_1"]').press_sequentially(
            address, delay=random.randint(50, 100)
        )
        await asyncio.sleep(1.5)
        try:
            suggestions = page.locator(".pac-item")
            if await suggestions.count() > 0:
                await suggestions.first.click()
                await asyncio.sleep(1)
        except:
            pass

        if apt_suffix:
            current_addr = await page.locator(
                'input[name="billing_address_1"]'
            ).input_value()
            await page.locator('input[name="billing_address_1"]').fill(
                f"{current_addr}, {apt_suffix}"
            )

        await page.fill('input[name="billing_phone"]', phone)

        # ТГ поле (если оно кастомное, оставим старое имя, но обернем в try)
        try:
            await page.fill('input[name="telegram"]', telegram)
        except:
            pass

        # Выбираем "Перевод на карту" (bacs - обычно такой ID у банковского перевода в Woo)
        await page.locator('text="Перевод на карту"').first.evaluate("el => el.click()")
        await asyncio.sleep(1)

        # Кликаем подтверждение через JS (в Woo это обычно кнопка #place_order)
        print("Подтверждаем заказ...")
        place_order_btn = page.locator("#place_order")
        if await place_order_btn.count() > 0:
            await place_order_btn.evaluate("el => el.click()")
        else:
            await page.locator('text="Подтвердить заказ"').first.evaluate(
                "el => el.click()"
            )

        print("Ожидание 15с обработки...")
        await asyncio.sleep(15)

        await page.wait_for_selector('text="Заказ оформлен успешно!"', timeout=60000)

        print(f"✅ [УСПЕХ] Заказ оформлен!")
        print(f" ---> Имя: {first_name} {last_name}")
        print(f" ---> Адрес: {address}")
        print(f" ---> Телефон: {phone}")
        print(f" ---> Telegram: {telegram}")

    except Exception as e:
        safe_url = url.split("/")[-2] if "/" in url else "error"
        print(f"[ОШИБКА в {safe_url}] {str(e).splitlines()[0]}")
        await page.screenshot(
            path=f"error_{safe_url}_{random.randint(100,999)}.png", full_page=True
        )
    finally:
        await browser.close()


async def main():
    async with async_playwright() as p:
        tasks = [run_single_order(p) for _ in range(2)]
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())

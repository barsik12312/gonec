import asyncio
from playwright.async_api import async_playwright


async def main():
    print("--- ТЕСТ ПРОКСИ (SOCKS5) ---")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Настройка прокси
        proxy_cfg = {
            "server": "http://194.226.232.56:9066",
            "username": "UyBsoH",
            "password": "VWmGMq",
        }
        print("Создаем контекст с прокси:", proxy_cfg["server"])
        context = await browser.new_context(proxy=proxy_cfg, ignore_https_errors=True)
        page = await context.new_page()

        print("\n1. Проверяем api.ipify.org...")
        try:
            resp = await page.goto("https://api.ipify.org", timeout=10000)
            ip = await page.inner_text("body")
            print("✅ Успех! IP маскировки:", ip.strip())
        except Exception as e:
            print("❌ Ошибка:", str(e).splitlines()[0])

        print("\n2. Проверяем gonec-eda.ru...")
        try:
            resp = await page.goto("https://gonec-eda.ru", timeout=15000)
            print(f"✅ Успех! Сайт открылся, статус: {resp.status}")
        except Exception as e:
            print("❌ Ошибка:", str(e).splitlines()[0])

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

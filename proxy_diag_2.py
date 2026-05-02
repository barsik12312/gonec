import asyncio
from playwright.async_api import async_playwright


async def check_proxy(proxy_dict, name):
    print(f"\n--- Тест: {name} ---")
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                proxy=proxy_dict, ignore_https_errors=True
            )
            page = await context.new_page()

            resp = await page.goto("https://api.ipify.org", timeout=10000)
            ip = await page.inner_text("body")
            print(f"✅ УСПЕХ! IP: {ip.strip()}")
            return True
        except Exception as e:
            print(f"❌ ОШИБКА: {str(e).splitlines()[0]}")
            return False
        finally:
            if "browser" in locals():
                await browser.close()


async def main():
    p1 = {"server": "http://mq0hEv:Xh7nZa@45.81.78.221:8000"}  # Inline auth
    p2 = {
        "server": "http://45.81.78.221:8000",
        "username": "mq0hEv",
        "password": "Xh7nZa",
    }  # Split auth

    await check_proxy(p1, "Формат 1 (Склейка в server)")
    await check_proxy(p2, "Формат 2 (Разделение username/password)")


if __name__ == "__main__":
    asyncio.run(main())

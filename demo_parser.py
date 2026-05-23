import os
import json
import time
import random
from typing import Dict, List, Any

# Рекомендуемые сторонние библиотеки для установки:
# pip install httpx playwright beautifulsoup4 curl_cffi

class DarkstoreParserDemo:
    def __init__(self):
        # Реалистичные заголовки для имитации браузера
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Origin": "https://lavka.yandex.ru",
            "Referer": "https://lavka.yandex.ru/",
            "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"macOS"',
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
        }
        
    def setup_geolocation_yandex_lavka(self, latitude: float, longitude: float) -> Dict[str, str]:
        """
        Метод показывает, как передать геолокацию для Яндекс Лавки.
        Лавка использует специальные Cookie и заголовки для определения склада.
        """
        # В реальном парсере координаты передаются в Cookie или специальных заголовках
        cookies = {
            # Пример куки с координатами (формат может отличаться)
            "location": f"{longitude}%2C{latitude}", 
            "yandex_gid": "213",  # Москва
        }
        
        # Также координаты часто передаются в заголовках запроса к API
        geo_headers = {
            **self.headers,
            "x-device-latitude": str(latitude),
            "x-device-longitude": str(longitude),
        }
        
        print(f"[Geo] Настройка координат: Lat {latitude}, Lon {longitude}")
        return geo_headers

    def scrape_api_example(self, api_url: str, params: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Демонстрация отправки запроса к API.
        Для реального обхода защиты Cloudflare/Qrator рекомендуется использовать curl_cffi:
        
        from curl_cffi import requests
        response = requests.get(api_url, headers=self.headers, params=params, impersonate="chrome120")
        """
        print(f"[API] Отправка запроса к {api_url}...")
        
        # Эмуляция ответа от API даркстора (структура реального ответа обычно содержит дерево категорий и товаров)
        mock_response = [
            {
                "category": "Молоко, сыр, яйца",
                "products": [
                    {
                        "sku": "100234",
                        "name": "Молоко Домик в деревне пастеризованное 3.2%",
                        "brand": "Домик в деревне",
                        "price": 119.00,
                        "discount_price": 99.00,
                        "in_stock": True,
                        "weight_g": 930
                    },
                    {
                        "sku": "100235",
                        "name": "Творог Простоквашино 9%",
                        "brand": "Простоквашино",
                        "price": 159.00,
                        "discount_price": None,
                        "in_stock": True,
                        "weight_g": 220
                    }
                ]
            },
            {
                "category": "Овощи и фрукты",
                "products": [
                    {
                        "sku": "200456",
                        "name": "Бананы импортные",
                        "brand": "",
                        "price": 149.00,
                        "discount_price": 129.00,
                        "in_stock": True,
                        "weight_g": 1000
                    }
                ]
            }
        ]
        
        # Имитируем сетевую задержку
        time.sleep(random.uniform(0.5, 1.5))
        return mock_response

    def scrape_with_playwright_demo(self):
        """
        Демонстрация использования Playwright (Браузерная автоматизация) для парсинга.
        Этот подход идеален, если API полностью защищено и требует прохождения JS-тестов браузера.
        """
        playwright_code = """
import asyncio
from playwright.async_api import async_playwright

async def run_playwright_scraper():
    async with async_playwright() as p:
        # Запуск скрытого браузера Chromium
        browser = await p.chromium.launch(headless=True)
        
        # Создаем контекст с кастомным User-Agent и размером экрана
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        
        page = await context.new_page()
        
        print("[Playwright] Открываем сайт...")
        await page.goto("https://lavka.yandex.ru")
        
        # Имитируем ввод адреса, если сайт запрашивает геолокацию
        # await page.click("text=Укажите адрес доставки")
        # await page.fill("input[type='text']", "Москва, Тверская улица, 1")
        # await page.press("input[type='text']", "Enter")
        # await page.wait_for_timeout(3000) # Ждем прогрузки каталога
        
        # Получение JSON-данных через перехват ответов сети (Network Interception)
        # Это мощнейший способ получить чистый JSON прямо из браузера!
        async def handle_response(response):
            if "/api/v2/menu" in response.url or "catalog" in response.url:
                try:
                    data = await response.json()
                    print(f"[Playwright] Перехвачен JSON с URL: {response.url}")
                    # Сохраняем перехваченные данные
                    with open("captured_catalog.json", "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=4)
                except Exception as e:
                    pass

        page.on("response", handle_response)
        
        # Скроллим страницу вниз для подгрузки товаров (Lazy Loading)
        print("[Playwright] Прокрутка страницы...")
        for _ in range(3):
            await page.mouse.wheel(0, 800)
            await asyncio.sleep(1.5)
            
        await browser.close()
        print("[Playwright] Сбор завершен!")

asyncio.run(run_playwright_scraper())
"""
        return playwright_code

if __name__ == "__main__":
    print("=" * 60)
    print("ДЕМОНСТРАЦИЯ ПРИНЦИПОВ РАБОТЫ ДАРКСТОР-ПАРСЕРА")
    print("=" * 60)
    
    parser = DarkstoreParserDemo()
    
    # Имитация установки геолокации для Москвы (Тверская 1)
    # Широта: 55.757, Долгота: 37.615
    geo_headers = parser.setup_geolocation_yandex_lavka(latitude=55.757, longitude=37.615)
    
    # Имитация запроса к API
    lavka_api_endpoint = "https://lavka.yandex.ru/api/v2/menu"
    products_catalog = parser.scrape_api_example(lavka_api_endpoint)
    
    # Выводим полученный каталог
    print("\n[Результат] Получен структурированный каталог:")
    for category_data in products_catalog:
        print(f"\nКатегория: {category_data['category']}")
        for prod in category_data['products']:
            discount_info = f" (Скидка! Старая цена: {prod['price']} руб.)" if prod['discount_price'] else ""
            actual_price = prod['discount_price'] if prod['discount_price'] else prod['price']
            print(f" - {prod['brand']} {prod['name']} ({prod['weight_g']}г) | Цена: {actual_price} руб.{discount_info}")
            
    print("\n" + "=" * 60)
    print("АВТОМАТИЗАЦИЯ ЧЕРЕЗ PLAYWRIGHT (ПЕРЕХВАТ СЕТЕВЫХ ЗАПРОСОВ)")
    print("=" * 60)
    print("Ниже представлен асинхронный код на Python, который запускает браузер Chromium,")
    print("имитирует поведение пользователя и перехватывает JSON-ответы от API:")
    print(parser.scrape_with_playwright_demo())

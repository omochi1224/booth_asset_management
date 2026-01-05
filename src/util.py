import datetime
import pprint
import re
import time
from datetime import datetime, timezone, timedelta

import requests
from bs4 import BeautifulSoup

from src.db import ShopRepository
from src.filter import item_filter

COOKIE_FILE = "./cookies.txt"  # Netscape (Mozilla) format

import http.cookiejar as cookielib  # 修正ポイント


def load_cookiejar_from_netscape(cookie_file):
    cj = cookielib.MozillaCookieJar()
    cj.load(cookie_file, ignore_discard=True, ignore_expires=True)
    return cj


def session_with_cookies(cookie_jar):
    time.sleep(1)
    s = requests.Session()
    print('外部アクセス中')
    # 安全のため標準ヘッダを設定（必要に応じて調整）
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; MyCrawler/1.0; +tsuyoshi.work1224@gmail.com)"
    })
    # requests の get/post に cookies 引数で cookiejar を渡す方法（確実）
    # もしくは session.cookies.update(dict_from_cookiejar(...)) で変換して入れることも可能
    return s


def get_with_cookiejar(session, url, cookiejar):
    # cookiejar を個別のリクエストに渡す（session の state を変えたくない時に便利）
    r = session.get(url, cookies=cookiejar, timeout=30)
    print(f"✅ アクセス中URL: {url}")
    r.raise_for_status()
    return r


def scrape_items_page(url, cookie_file, soup=None) -> dict:
    if soup != None:
        cj = load_cookiejar_from_netscape(cookie_file)
        s = session_with_cookies(cj)
        r = get_with_cookiejar(s, url, cj)
        soup = BeautifulSoup(r.text, "html.parser")

    # ここでスクレイピング処理（例：タイトル取得）
    title = soup.title.string if soup.title else ""

    shop_elements = soup.find_all("div", class_="mb-16 bg-white p-16 desktop:rounded-8 desktop:py-24 desktop:px-40")

    shops = []
    for element in shop_elements:
        shop_name = element.find('div', class_="text-14 text-text-gray600 break-all").get_text() if element else ""
        shop_item_link = element.find('a', class_='no-underline').get('href')
        item_name = element.find('div',
                                 class_='text-text-default font-bold text-16 mb-8 break-all').get_text() if element else ""

        download_links_elements = element.find_all('div',
                                                   class_='mt-16') if element else ""

        image = element.find('img', class_='l-library-item-thumbnail').get('src') if element else ""

        items = []
        for download_links_element in download_links_elements:

            link = ""
            is_item = download_links_element.find('div', class_='js-download-button')
            if is_item != None:
                link = download_links_element.find('div', class_='js-download-button').get('data-href') if element else ""

            file_name = ""
            is_file_name = download_links_element.find('div', class_='min-w-0 break-words whitespace-pre-line')
            if is_file_name != None:
                file_name = download_links_element.find('div', class_='min-w-0 break-words whitespace-pre-line').get_text() if element else ""

            item_name_tags = item_filter(item_name)
            file_name_tags = item_filter(file_name)

            tags = [*item_name_tags, *file_name_tags, shop_name]

            item = Item(
                name=item_name,
                link=link,
                tags=tags,
                file_name=file_name,
                image=image,
                item_link=shop_item_link,
                download_link=link,
            )
            items.append(item)

        shop = Shop(
            name=shop_name,
            items=items,
            category=[]
        )

        shops.append(shop)



    return {"url": r.url, "status": r.status_code, "title": title, "shops": shops}


def convert_to_iso8601_jst(text: str) -> str:
    """
    '注文日時: YYYY/MM/DD HH:MM:SS' の形式の文字列を
    ISO8601形式（JST: UTC+09:00）に変換する関数。

    例:
        入力: "注文日時: 2025/10/25 14:00:22"
        出力: "2025-10-25T14:00:22+09:00"
    """
    # 前後の空白除去および '注文日時:' を削除
    cleaned = text.replace("注文日時:", "").strip().replace("注文日時：", "").strip()

    # JSTタイムゾーン定義
    JST = timezone(timedelta(hours=9))

    # 日時文字列をdatetimeに変換し、タイムゾーンを付与
    dt = datetime.strptime(cleaned, "%Y/%m/%d %H:%M:%S").replace(tzinfo=JST)

    # ISO8601形式で返す
    return dt.isoformat()


from src.shop import Shop
from src.item import Item


def update(url, cookie_file):
    cj = load_cookiejar_from_netscape(cookie_file)
    s = session_with_cookies(cj)
    r = get_with_cookiejar(s, url, cj)
    soup = BeautifulSoup(r.text, "html.parser")

    # 最終ページのURLを取得
    last_page_url = soup.find('a', class_='nav-item last-page').get('href')
    last_page_number = re.findall(r'\d+', last_page_url)[0]

    repo = ShopRepository()

    for page in range(1, int(last_page_number) + 1):
        time.sleep(1)
        url_params = url + "?page=" + str(page)
        print(url_params)

        order_history = scrape_items_page(url_params, cookie_file, soup)

        for order_shop in order_history['shops']:
            repo.insert(order_shop)



def main(url, cookie_file):
    if url == "":
        return
    cj = load_cookiejar_from_netscape(cookie_file)
    s = session_with_cookies(cj)
    r = get_with_cookiejar(s, url, cj)
    soup = BeautifulSoup(r.text, "html.parser")

    # 最終ページのURLを取得
    last_page_url = soup.find('a', class_='nav-item last-page').get('href')
    last_page_number = re.findall(r'\d+', last_page_url)[0]

    repo = ShopRepository()

    for page in range(1, int(last_page_number) + 1):
        time.sleep(1)
        url_params = url + "?page=" + str(page)
        print(url_params)

        order_history = scrape_items_page(url_params, cookie_file, soup)

        for order_shop in order_history['shops']:
            repo.insert(order_shop)

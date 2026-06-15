#!/usr/bin/env python3
"""
湖北省人民政府门户网站 - 时政要闻爬虫
爬取新闻标题、发布时间、来源、正文，支持分页和去重，输出 CSV
"""

import csv
import os
import re
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime

BASE_URL = "https://www.hubei.gov.cn"
LIST_PAGE_URL = "https://www.hubei.gov.cn/szyw/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
REQUEST_DELAY = 1.5
MAX_RETRIES = 3
TIMEOUT = 15

CSV_FILE = "news_data.csv"
ERROR_LOG = "error.log"
SEEN_URLS_FILE = "seen_urls.txt"

def get_seen_urls():
    if not os.path.exists(SEEN_URLS_FILE):
        return set()
    with open(SEEN_URLS_FILE, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}

def save_seen_url(url):
    with open(SEEN_URLS_FILE, "a", encoding="utf-8") as f:
        f.write(url + "\n")

def log_error(msg):
    with open(ERROR_LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat()} - {msg}\n")

def fetch_html(url, retry=0):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        resp.encoding = 'utf-8'
        if resp.status_code == 200:
            return resp.text
        else:
            log_error(f"HTTP {resp.status_code} on {url}")
            return None
    except Exception as e:
        if retry < MAX_RETRIES:
            time.sleep(2)
            return fetch_html(url, retry+1)
        else:
            log_error(f"Failed after {MAX_RETRIES} retries: {url} - {e}")
            return None

def extract_news_links_from_listpage(html, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    links = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.endswith('.shtml') and '/2026' in href:
            full_url = urljoin(base_url, href)
            links.append(full_url)
    return list(dict.fromkeys(links))

def extract_detail_info(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    
    title_elem = soup.find('h1')
    title = title_elem.get_text(strip=True) if title_elem else "无标题"
    
    time_text = None
    potential_time_div = soup.select('body > div:nth-of-type(3) > div:nth-of-type(3) > div:nth-of-type(1)')
    if potential_time_div:
        time_text = potential_time_div[0].get_text(strip=True)
    else:
        for elem in soup.find_all(['div', 'span', 'p']):
            text = elem.get_text(strip=True)
            if re.search(r'\d{4}-\d{2}-\d{2}', text):
                time_text = text
                break
    publish_time = time_text if time_text else "未知时间"
    
    source = "未知来源"
    source_div = soup.select('body > div:nth-of-type(3) > div:nth-of-type(3) > div:nth-of-type(2)')
    if source_div:
        source = source_div[0].get_text(strip=True)
    else:
        content_div = soup.select('body > div:nth-of-type(3) > div:nth-of-type(4)')
        if content_div:
            first_p = content_div[0].find('p')
            if first_p:
                first_text = first_p.get_text(strip=True)
                match = re.search(r'(来源[：:]\s*([^。]+))|((新华社|人民日报|湖北日报|本报|湖北政府网)[^。]*)', first_text)
                if match:
                    source = match.group(0).replace('来源：', '').replace('来源:', '').strip()
    
    content_div = soup.select('body > div:nth-of-type(3) > div:nth-of-type(4)')
    if not content_div:
        content_div = soup.select('.content') or soup.select('article')
    if content_div:
        paragraphs = content_div[0].find_all('p')
        if paragraphs:
            content = '\n'.join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
        else:
            content = content_div[0].get_text(strip=True)
    else:
        content = "正文提取失败"
    
    return {
        "url": url,
        "title": title,
        "publish_time": publish_time,
        "source": source,
        "content": content
    }

def append_to_csv(data, filename=CSV_FILE):
    file_exists = os.path.isfile(filename)
    with open(filename, 'a', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=['url', 'title', 'publish_time', 'source', 'content'])
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)

def crawl_list_page(page_url):
    print(f"正在获取列表页: {page_url}")
    html = fetch_html(page_url)
    if not html:
        return []
    links = extract_news_links_from_listpage(html, BASE_URL)
    print(f"  发现 {len(links)} 条新闻链接")
    return links

def generate_page_urls():
    urls = [LIST_PAGE_URL]
    page_num = 1
    while True:
        next_url = f"https://www.hubei.gov.cn/szyw/index{page_num}.html"
        urls.append(next_url)
        page_num += 1
        if page_num > 10:
            break
    return urls

def main():
    print("===== 湖北省政府时政要闻爬虫开始 =====")
    seen_urls = get_seen_urls()
    print(f"已加载 {len(seen_urls)} 条已爬记录")
    
    list_page_urls = generate_page_urls()
    new_count = 0
    
    for list_url in list_page_urls:
        try:
            test_resp = requests.head(list_url, headers=HEADERS, timeout=5)
        except:
            print(f"列表页 {list_url} 无法访问，停止分页。")
            break
        if test_resp.status_code != 200:
            print(f"列表页 {list_url} 不存在（HTTP {test_resp.status_code}），停止分页。")
            break
        detail_links = crawl_list_page(list_url)
        if not detail_links:
            print(f"列表页 {list_url} 未提取到链接，可能已无内容。")
            if list_url == LIST_PAGE_URL and not detail_links:
                print("首页未提取到任何新闻，请检查页面结构。")
                break
            continue
        
        for link in detail_links:
            if link in seen_urls:
                print(f"跳过已爬取: {link}")
                continue
            print(f"正在爬取: {link}")
            html = fetch_html(link)
            if not html:
                continue
            news_data = extract_detail_info(html, link)
            append_to_csv(news_data)
            save_seen_url(link)
            seen_urls.add(link)
            new_count += 1
            print(f"  已保存: {news_data['title'][:30]}...")
            time.sleep(REQUEST_DELAY)
        time.sleep(1)
    
    print(f"爬虫完成，新增新闻 {new_count} 条，总计已爬 {len(seen_urls)} 条。")

if __name__ == "__main__":
    main()
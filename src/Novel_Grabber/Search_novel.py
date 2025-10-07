import requests
from bs4 import BeautifulSoup
import re

class WenkuChinaSearch:
    def __init__(self):
        self.base_url = "https://www.wenkuchina.com/modules/article/search.php"
        self.sub_url = "https://www.wenkuchina.com/search/{}/{}.html"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0 Safari/537.36"
        }

    def extract_popularity(self, script_text):
        """
        从 JavaScript 调用中提取热度数字并转换为“万”单位
        """
        match = re.search(r"towan\('(\d+)'\)", script_text)
        if match:
            raw_number = int(match.group(1))
            return str(raw_number)
            # raw_number = int(match.group(1))
            # if raw_number >= 10000:
            #     return f"{raw_number // 10000}万"
            # else:
            #     return str(raw_number)
        return ""

    def search(self, keyword):
        """
        搜索小说并提取详细信息
        :param keyword: 搜索关键词
        :return: 页面数上限和包含小说信息的列表
        """
        params = {
            "searchkey": keyword,
            "searchtype": "all"
        }

        response = requests.get(self.base_url, headers=self.headers, params=params)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"请求失败，状态码：{response.status_code}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        results = []

        page_nums = int(soup.find('a', class_='last').get_text())

        for item in soup.select("div.search-result-list.clearfix"):
            try:
                # 封面图
                img_tag = item.select_one("div.imgbox img")
                image_url = img_tag["src"] if img_tag else ""

                # 标题和链接
                title_tag = item.select_one("h2.tit a")
                title = title_tag.get_text(strip=True) if title_tag else ""
                novel_url = title_tag["href"] if title_tag else ""

                # 简介
                desc_tag = item.select_one("div.se-result-infos p")
                description = desc_tag.get_text(strip=True) if desc_tag else ""

                # 作者、来源、状态、热度
                bookinfo = item.select_one("div.bookinfo")
                author = source = status = popularity = ""

                if bookinfo:
                    info_parts = bookinfo.find_all(["a", "span"])
                    if len(info_parts) >= 4:
                        author = info_parts[0].get_text(strip=True)
                        source = info_parts[1].get_text(strip=True)
                        status = info_parts[2].get_text(strip=True)

                    # 热度从 script 中提取
                    script_tag = bookinfo.find("script")
                    if script_tag and script_tag.string:
                        popularity = self.extract_popularity(script_tag.string)

                results.append({
                    "title": title,
                    "url": novel_url,
                    "image": image_url,
                    "author": author,
                    "source": source,
                    "status": status,
                    "popularity": popularity,
                    "description": description
                })
            except Exception as e:
                print(f"解析出错：{e}")
                continue

        return page_nums, results

    def get_subsearch_pages(self, keyword, page_id=2):
        """
        搜索小说并提取详细信息
        :param keyword: 搜索关键词
        :param page_id: 需要获取的第几个页面
        :return: 包含小说信息的列表
        """
        sub_url = self.sub_url.format(keyword, page_id)
        response = requests.get(sub_url, headers=self.headers)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"请求失败，状态码：{response.status_code}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        results = []

        for item in soup.select("div.search-result-list.clearfix"):
            try:
                # 封面图
                img_tag = item.select_one("div.imgbox img")
                image_url = img_tag["src"] if img_tag else ""

                # 标题和链接
                title_tag = item.select_one("h2.tit a")
                title = title_tag.get_text(strip=True) if title_tag else ""
                novel_url = title_tag["href"] if title_tag else ""

                # 简介
                desc_tag = item.select_one("div.se-result-infos p")
                description = desc_tag.get_text(strip=True) if desc_tag else ""

                # 作者、来源、状态、热度
                bookinfo = item.select_one("div.bookinfo")
                author = source = status = popularity = ""

                if bookinfo:
                    info_parts = bookinfo.find_all(["a", "span"])
                    if len(info_parts) >= 4:
                        author = info_parts[0].get_text(strip=True)
                        source = info_parts[1].get_text(strip=True)
                        status = info_parts[2].get_text(strip=True)

                    # 热度从 script 中提取
                    script_tag = bookinfo.find("script")
                    if script_tag and script_tag.string:
                        popularity = self.extract_popularity(script_tag.string)

                results.append({
                    "title": title,
                    "url": novel_url,
                    "image": image_url,
                    "author": author,
                    "source": source,
                    "status": status,
                    "popularity": popularity,
                    "description": description
                })
            except Exception as e:
                print(f"解析出错：{e}")
                continue

        return results




if __name__ == "__main__":
    spider = WenkuChinaSearch()
    keyword = "不时"
    page_nums, novels = spider.search(keyword)

    print(f"总页面数为: {page_nums}")
    for i, novel in enumerate(novels, 1):
        print(f"{i}. 📘 {novel['title']}")
        print(f"   🔗 链接: {novel['url']}")
        print(f"   🖼️ 封面: {novel['image']}")
        print(f"   👤 作者: {novel['author']}")
        print(f"   🏷️ 来源: {novel['source']}")
        print(f"   📖 状态: {novel['status']}")
        print(f"   🔥 热度: {novel['popularity']}")
        print(f"   🧾 简介: {novel['description']}\n")

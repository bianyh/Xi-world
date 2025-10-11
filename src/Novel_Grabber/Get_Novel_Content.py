import requests
from bs4 import BeautifulSoup

class WenkuChinaLatestUpdate:
    def __init__(self):
        self.url = "https://www.wenkuchina.com/wenku/lastupdate_0_0_0_0_0_0_0_{}.html"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0 Safari/537.36"
        }

    def fetch_books(self, page_id):
        """
        从最近更新页面爬取所有书籍信息
        :return: 包含书籍信息的列表
        """
        url = self.url.format(page_id)
        response = requests.get(url, headers=self.headers)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"请求失败，状态码：{response.status_code}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        results = []

        for item in soup.select("div.bookbox.fl"):
            try:
                # 封面图
                img_tag = item.select_one("div.bookimg img")
                image_url = img_tag["src"] if img_tag else ""

                # 小说标题和链接
                title_tag = item.select_one("div.bookname a")
                title = title_tag.get_text(strip=True) if title_tag else ""
                novel_url = title_tag["href"] if title_tag else ""

                # 作者、来源、更新时间
                info_tags = item.select("div.bookilnk span")
                author = info_tags[0].get_text(strip=True) if len(info_tags) > 0 else ""
                source = info_tags[1].get_text(strip=True) if len(info_tags) > 1 else ""
                update_date = info_tags[2].get_text(strip=True) if len(info_tags) > 2 else ""

                # 简介
                intro_tag = item.select_one("div.bookintro")
                description = intro_tag.get_text(strip=True) if intro_tag else ""

                # 最新章节标题和链接
                chapter_tag = item.select_one("div.bookupdate a")
                latest_chapter = chapter_tag.get_text(strip=True) if chapter_tag else ""
                chapter_url = chapter_tag["href"] if chapter_tag else ""

                results.append({
                    "title": title,
                    "url": novel_url,
                    "image": image_url,
                    "author": author,
                    "source": source,
                    "update_date": update_date,
                    "description": description,
                    "latest_chapter": latest_chapter,
                    "chapter_url": chapter_url
                })
            except Exception as e:
                print(f"解析出错：{e}")
                continue

        return results


    def fetch_chapters(self, url):
        """
        从url中获取章节url
        :return: 章节信息的url
        """
        response = requests.get(url, headers=self.headers)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"请求失败，状态码：{response.status_code}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        read_url = soup.select_one('a.btn.read-btn')['href'] if soup.select_one('a.btn.read-btn') else ""

        if read_url:
            response = requests.get(read_url, headers=self.headers)
            response.encoding = 'utf-8'

            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                return []

            soup = BeautifulSoup(response.text, "html.parser")

            chapters = []

            for item in soup.select("ul.catalog-list li"):
                try:
                    a_tag = item.select_one("a")
                    title = a_tag.get_text(strip=True)
                    url = a_tag["href"]

                    # 提取字数（如“（1234字）”）
                    word_match = re.search(r"（(\d+)字）", item.get_text())
                    word_count = int(word_match.group(1)) if word_match else 0

                    chapters.append({
                        "title": title,
                        "url": url,
                        "word_count": word_count
                    })
                except Exception as e:
                    print(f"解析章节出错：{e}")
                    continue

            return chapters


def print_books(books):
    for i, book in enumerate(books, 1):
        print(f"{i}. 📘 {book['title']}")
        print(f"   🔗 链接: {book['url']}")
        print(f"   🖼️ 封面: {book['image']}")
        print(f"   👤 作者: {book['author']}")
        print(f"   🏷️ 来源: {book['source']}")
        print(f"   📅 更新时间: {book['update_date']}")
        print(f"   📄 最新章节: {book['latest_chapter']}")
        print(f"   🔗 章节链接: {book['chapter_url']}")
        print(f"   🧾 简介: {book['description']}\n")


if __name__ == "__main__":
    spider = WenkuChinaLatestUpdate()
    for i in range(1, 2):
        books = spider.fetch_books(i)
        print_books(books)
        for book in books:
            book_url = book["url"]


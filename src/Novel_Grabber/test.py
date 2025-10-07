import requests
from bs4 import BeautifulSoup

# 设置请求头，模拟浏览器访问
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36'
}

# 目标网址
url = 'https://www.wenkuchina.com/modules/article/search.php?searchkey=我的&searchtype=all'

# 发起请求
response = requests.get(url, headers=headers)

# 检查响应状态
if response.status_code == 200:
    # 解析 HTML 内容
    soup = BeautifulSoup(response.text, 'html.parser')

    # 示例：提取所有链接
    links = soup.find_all('a')
    for link in links[:10]:  # 只显示前10个链接
        print(link.get('href'))
else:
    print(f"请求失败，状态码：{response.status_code}")



# https://www.wenkuchina.com/modules/article/search.php?searchkey=我的&searchtype=all

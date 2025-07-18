# 本项目来源于和鲸社区，使用转载需要标注来源
# 作者: Luke
# 来源: https://www.heywhale.com/mw/project/61380ae0bc40120017ea8659
# 需求1：爬取搜狗首页的页面数据

import requests
# url="http://www.sogou.com"
# reponse=requests.get(url=url)
# page_text=reponse.text
# print(page_text)
#
# with open('./sogou.html','w',encoding='utf-8')as fp:
#     fp.write(page_text)



# 需求2：爬取搜狗指定词条对应的搜索结果页面




# 需求3：破解百度翻译
import json
post_url = 'https://fanyi.baidu.com/sug'
headers = {
    'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.159 Safari/537.36'
}


word = input('enter a word:')
data = {
    'kw':word
}

response = requests.post(url = post_url, data = data, headers = headers)

dic_obj = response.json()
print(dic_obj)
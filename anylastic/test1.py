# 本项目来源于和鲸社区，使用转载需要标注来源
# 作者: Luke
# 来源: https://www.heywhale.com/mw/project/61380ae0bc40120017ea8659
# 向www.gitbook.cn网站发送get请求
import requests
target = 'http://gitbook.cn/'
req = requests.get(url=target)
print(len(req.text))
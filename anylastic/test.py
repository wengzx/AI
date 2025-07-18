import requests
from loguru import logger


re=requests.get(url="https://www.baidu.com/", headers={}, params={})
# print(re.text)

logger.add('hello.log')

logger.debug('i am in log file')

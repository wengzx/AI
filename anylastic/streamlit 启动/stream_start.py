from time import process_time_ns

import requests

cookies = {
    'proxy-tracking-id': '5pqyqi9g91k1wulb7e6uv6ykwjo0tvwy',
    '_ga': 'GA1.3.1635531631.1742204152',
    'hubspotutk': 'b73268f272e8f2335eaabe43efa3af74',
    'ajs_anonymous_id': '782c9617-027a-4d7d-bf90-939d734d18ef',
    'streamlit_session': 'MTc0NDAwNTcyN3xOTUxSU1owUktDQzEwcWhCcmZFaER3eG5DQW5yaENuS2d3MzVpdVlKazlsOXpwcnh3eFEwNzNxcHdXMXJTNE1zTGJVRHY3bTFRdzJ0RGVXS0RhNjNFQ0dSbUlWdEpZem8tRUhOcU1QazBIRTY4aHNqNTIwQUxqUi1HVjFPSjRoa010NlZhQmxYTF94T0pzUW5IWXFuajBBNnVId05oOGFKU1VVcS1ncWE2b0gxUGNvZENDVm54b1ZldEE9PXw3-GhSL-InR_KRsT5tK-eTx1M6ulhR4b9uEyP47d-uvA==',
    '_gid': 'GA1.3.1705301255.1744005728',
    '_streamlit_csrf': 'MTc0NDAwNTcyOHxJbEV3ZUd4WFdHeFFUMGRWTVZkWFl6VlNNR3g0VVd0TmQxWXdVa2hOVmxab1lqTk5ORkV4YkVsV2JHczlJZz09fGsNLplP_oXOwRchrMG4vlBfRFwQHDsNmtLNhIJmCtqg',
    '_hp2_id.269788835': '%7B%22userId%22%3A%224205230432171905%22%2C%22pageviewId%22%3A%226442990385190895%22%2C%22sessionId%22%3A%228331297956391078%22%2C%22identity%22%3Anull%2C%22trackerVersion%22%3A%224.0%22%7D',
    '_hp2_ses_props.269788835': '%7B%22ts%22%3A1744005729643%2C%22d%22%3A%22apitest.streamlit.app%22%2C%22h%22%3A%22%2F%22%7D',
    '__hstc': '225580997.b73268f272e8f2335eaabe43efa3af74.1742204154805.1743559059986.1744005729550.14',
    '__hssrc': '1',
    '__hssc': '225580997.1.1744005729550',
    '_dd_s': 'aid=a67e62b1-0caa-438b-b828-9c2981af6ce3&logs=0&expire=1744006823542&rum=0',
}

headers = {
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
    # 'content-length': '0',
    'origin': 'https://apitest.streamlit.app',
    'priority': 'u=1, i',
    'referer': 'https://apitest.streamlit.app/',
    'sec-ch-ua': '"Microsoft Edge";v="135", "Not-A.Brand";v="8", "Chromium";v="135"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36 Edg/135.0.0.0',
    'x-csrf-token': 'SFJxMDVwSWJoTHZpM3BBeEJLMlpiS0tSdHFneHBOSEYLHhRpTD9xB10VEVB0OTA6AXtlHiV6HjMbAl87KQYeHw==',
    'x-streamlit-machine-id': 'fd081413-ae61-4fdd-ba4f-f397c06919c2',
    # 'cookie': 'proxy-tracking-id=5pqyqi9g91k1wulb7e6uv6ykwjo0tvwy; _ga=GA1.3.1635531631.1742204152; hubspotutk=b73268f272e8f2335eaabe43efa3af74; ajs_anonymous_id=782c9617-027a-4d7d-bf90-939d734d18ef; streamlit_session=MTc0NDAwNTcyN3xOTUxSU1owUktDQzEwcWhCcmZFaER3eG5DQW5yaENuS2d3MzVpdVlKazlsOXpwcnh3eFEwNzNxcHdXMXJTNE1zTGJVRHY3bTFRdzJ0RGVXS0RhNjNFQ0dSbUlWdEpZem8tRUhOcU1QazBIRTY4aHNqNTIwQUxqUi1HVjFPSjRoa010NlZhQmxYTF94T0pzUW5IWXFuajBBNnVId05oOGFKU1VVcS1ncWE2b0gxUGNvZENDVm54b1ZldEE9PXw3-GhSL-InR_KRsT5tK-eTx1M6ulhR4b9uEyP47d-uvA==; _gid=GA1.3.1705301255.1744005728; _streamlit_csrf=MTc0NDAwNTcyOHxJbEV3ZUd4WFdHeFFUMGRWTVZkWFl6VlNNR3g0VVd0TmQxWXdVa2hOVmxab1lqTk5ORkV4YkVsV2JHczlJZz09fGsNLplP_oXOwRchrMG4vlBfRFwQHDsNmtLNhIJmCtqg; _hp2_id.269788835=%7B%22userId%22%3A%224205230432171905%22%2C%22pageviewId%22%3A%226442990385190895%22%2C%22sessionId%22%3A%228331297956391078%22%2C%22identity%22%3Anull%2C%22trackerVersion%22%3A%224.0%22%7D; _hp2_ses_props.269788835=%7B%22ts%22%3A1744005729643%2C%22d%22%3A%22apitest.streamlit.app%22%2C%22h%22%3A%22%2F%22%7D; __hstc=225580997.b73268f272e8f2335eaabe43efa3af74.1742204154805.1743559059986.1744005729550.14; __hssrc=1; __hssc=225580997.1.1744005729550; _dd_s=aid=a67e62b1-0caa-438b-b828-9c2981af6ce3&logs=0&expire=1744006823542&rum=0',
}



# 唤醒网站
response = requests.post('https://apitest.streamlit.app/api/v2/app/resume', cookies=cookies, headers=headers)

print(response.text)

with open("time.txt", "a") as file:
    current_time="4555"
    file.write(f"dsadas{current_time}")
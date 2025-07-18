import requests
import json


def run_interface_tests(url, method, headers, data):
    try:
        # 解析请求头
        headers_dict = {}
        if headers:
            headers_dict = {header.split(':')[0].strip(): header.split(':')[1].strip() for header in headers.split('\n')
                            if ':' in header}

        # 解析请求体
        data_dict = None
        if data:
            try:
                data_dict = json.loads(data)  # 解析JSON格式的请求体
            except json.JSONDecodeError:
                return {'error': '请求体必须是有效的 JSON 格式。'}

        # 设置超时时间
        timeout_seconds = 30

        # 根据HTTP方法发送请求
        if method == 'GET':
            response = requests.get(url, headers=headers_dict, timeout=timeout_seconds)
        elif method == 'POST':
            response = requests.post(url, headers=headers_dict, json=data_dict, timeout=timeout_seconds)
        elif method == 'PUT':
            response = requests.put(url, headers=headers_dict, json=data_dict, timeout=timeout_seconds)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers_dict, timeout=timeout_seconds)
        else:
            return {'error': '不支持的 HTTP 方法'}

        # 返回结果
        return {
            'status_code': response.status_code,
            'response_body': response.json() if response.content and 'application/json' in response.headers.get(
                'Content-Type', '') else response.text
        }
    except requests.exceptions.Timeout:
        return {'error': '请求超时，请稍后重试。'}
    except Exception as e:
        return {'error': str(e)}

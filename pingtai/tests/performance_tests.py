import os

def run_performance_tests(url, num_users):
    os.system(f"locust -f tests/performance_tests.py --headless -u {num_users} -r 1 --host {url}")
    return {'status': '压力测试已开始，请查看控制台输出以获取详细信息。'}

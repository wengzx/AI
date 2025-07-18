from flask import Flask, render_template, request, redirect, url_for, jsonify,flash,session
import requests
from tests.interface_tests import run_interface_tests
from tests.automation_tests import run_automation_tests
from tests.performance_tests import run_performance_tests
import subprocess
import os
import tempfile


# ui自动化测试所需库
from threading import Thread
from selenium import webdriver
import unittest
import os

# 性能测试所需库
import concurrent.futures
import time
import psutil
import json

# 数据库所需三方库
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'supersecretkey'

# =====================
# MySQL配置    注意flask版本和flask_mysqldb版本要兼容  当前flask版本为2.0  flask_mysqldb版本为0.2.0
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'root'
app.config['MYSQL_DB'] = 'autotest'



# app.config['MYSQL_HOST'] = 'rm-wz91136429opn0crwwo.mysql.rds.aliyuncs.com'
# app.config['MYSQL_USER'] = 're_puchen_test'
# app.config['MYSQL_PASSWORD'] = 'R40VeJGkg7yE35k'
# app.config['MYSQL_DB'] = 'lingxing_data'


mysql = MySQL(app)
print(mysql)
if mysql:
    print(111)
else:
    print(2222)


# 注册页面
@app.route('/register', methods=['GET', 'POST'])
def register():
    print(mysql)
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']


        # 使用 generate_password_hash 加密密码
        hashed_password = generate_password_hash(password)
        print("hashed_password")
        print(hashed_password)

        # 插入用户到数据库
        print(mysql.connection)
        cur = mysql.connection.cursor()


        cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, hashed_password))
        mysql.connection.commit()
        cur.close()

        return redirect(url_for('login'))

    return render_template('register.html')


# 登录页面
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", [username])
        user = cur.fetchone()
        cur.close()

        # 检查用户是否存在以及密码是否正确
        if user and check_password_hash(user[2], password):
            session['logged_in'] = True
            session['username'] = user[1]
            return redirect(url_for('index'))
        else:
            return "用户名或密码错误"

    return render_template('login.html')


# 注销账号
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# ================================

# 设置测试脚本存放目录
TEST_FOLDER = 'tests'



# 启动浏览器并运行指定的测试脚本
def run_ui_tests(test_script):
    # 初始化 Selenium WebDriver
    driver = webdriver.Edge()  # 确保您已下载了 chromedriver 并配置在环境变量中

    try:
        # 加载指定的测试脚本
        suite = unittest.TestLoader().loadTestsFromName(test_script)
        runner = unittest.TextTestRunner()
        runner.run(suite)
    finally:
        driver.quit()

# 动态获取测试脚本列表
def get_test_scripts():
    scripts = []
    for file in os.listdir(TEST_FOLDER):
        if file.endswith('.py'):
            scripts.append(file[:-3])  # 移除文件扩展名 .py
    return scripts

# ================================
# 首页
@app.route('/')
def index():
    if 'logged_in' in session:
        return render_template('index.html')
    else:
        return redirect(url_for('login'))


# 接口测试页面
@app.route('/interface_test', methods=['GET', 'POST'])
def interface_test():
    if request.method == 'POST':
        url = request.form['url']
        method = request.form['method']
        headers = request.form['headers']
        data = request.form['data']

        # 运行接口测试
        response = run_interface_tests(url, method, headers, data)
        return render_template('results.html', results=response)

    return render_template('interface_test.html')



# ======================================================================================
# ui自动化测试页面
@app.route('/automation_test', methods=['GET'])
def automation_test():
    scripts = get_test_scripts()
    return render_template('automation_test.html',scripts=scripts)


# ui自动化测试
@app.route('/run_tests', methods=['POST'])
def run_tests():
    test_script = request.form.get('test_script')
    if test_script:
        try:
            # 构建测试脚本的完整模块路径（例如：tests.ui_test_script）
            full_script_path = f"{TEST_FOLDER}.{test_script}"
            # 启动线程运行测试
            thread = Thread(target=run_ui_tests, args=(full_script_path,))
            thread.start()
            flash("UI 测试正在后台运行。请检查日志输出。")
        except Exception as e:
            flash(f"测试运行失败: {e}")
    else:
        flash("请选择一个测试脚本。")

    return redirect(url_for('automation_test'))


# ======================================================================================



# ui测试选择文件形式
# @app.route('/run_ui_test', methods=['POST'])
# def run_ui_test():
#     try:
#         # Run the Selenium UI test script
#         print(2222)
#         result = subprocess.run(['runas', '/user:Administrator','E:/pycharm_project/pythonProject/venv/Scripts/', 'E:/pycharm_project/pythonProject/pingtai/7bet_ui_test.py'], capture_output=True, text=True)
#         print(result)
#         # Capture the output from the script
#         if result.returncode == 0:
#             output = result.stdout
#         else:
#             output = f"Error occurred while running the test: {result.stderr}"
#
#         return jsonify({'result': output})
#     except Exception as e:
#         return jsonify({'result': f"An error occurred: {str(e)}"})

# ======================================================================================




# ======================================================================================


# 压力测试页面
# @app.route('/performance_test', methods=['GET', 'POST'])
# def performance_test():
#     if request.method == 'POST':
#         url = request.form['url']
#         num_users = int(request.form['num_users'])
#
#         # 运行压力测试
#         results = run_performance_tests(url, num_users)
#         return render_template('results.html', results=results)
#
#     return render_template('performance_test.html')

# 发送请求并测量响应时间的函数
def send_request(url, method, data=None):
    try:
        start_time = time.time()
        if method == 'GET':
            response = requests.get(url)
        elif method == 'POST':
            response = requests.post(url, json=data)
        end_time = time.time()

        # Calculate response time
        response_time = end_time - start_time
        return {
            'response_time': response_time,
            'status_code': response.status_code
        }
    except Exception as e:
        return {'response_time': None, 'status_code': 0, 'error': str(e)}


# 执行并发压测测试的功能
def load_test(url, concurrency, method, data=None):
    response_times = []
    errors = []
    total_requests = concurrency

    # Concurrent execution of requests
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(send_request, url, method, data) for _ in range(concurrency)]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result['response_time'] is not None:
                response_times.append(result['response_time'])
            else:
                errors.append(result['error'])

    # Calculate performance metrics
    if response_times:
        max_response_time = max(response_times)
        min_response_time = min(response_times)
        avg_response_time = sum(response_times) / len(response_times)
        total_response_time=sum(response_times)
        throughput = len(response_times) / sum(response_times)
    else:
        max_response_time = min_response_time = avg_response_time = throughput = 0

    # Calculate error rate
    error_rate = (len(errors) / total_requests) * 100  # Percentage of errors


    # System metrics
    cpu_usage = psutil.cpu_percent(interval=1)
    memory_usage = psutil.virtual_memory().percent

    return {
        'max_response_time': max_response_time,
        'min_response_time': min_response_time,
        'avg_response_time': avg_response_time,
        'total_response_time': total_response_time,
        'throughput': throughput,
        'error_rate': error_rate,
        'cpu_usage': cpu_usage,
        'memory_usage': memory_usage,
        'errors': errors
    }

@app.route('/performance_test', methods=['GET'])
def performance_test():
    return render_template('performance_test.html')


# @app.route('/automation_test', methods=['GET'])
# def automation_test():
#     scripts = get_test_scripts()
#     return render_template('automation_test.html',scripts=scripts)

@app.route('/test', methods=['POST'])
def test():
    url = request.form['url']
    abandon_url=['http://10.20.35.76:5000/','http://10.20.35.76:5000/automation_test',
                 'http://10.20.35.76:5000/index','http://10.20.35.76:5000/login',
                 'http://10.20.35.76:5000/results','http://10.20.35.76:5000/test_case',
                 'http://10.20.35.76:5000/register','http://10.20.35.76:5000/test']

    if url not in abandon_url:
        try:
            url = request.form['url']
            concurrency = int(request.form['concurrency'])
            method = request.form['method']
            post_data = request.form.get('post_data', None)

            # Parse JSON data if POST method is selected
            data = None
            if method == 'POST' and post_data:
                try:
                    data = json.loads(post_data)
                except json.JSONDecodeError as e:
                    return jsonify({'error': 'Invalid JSON data for POST request.'}), 400

            result = load_test(url, concurrency, method, data)
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        return("你是傻逼，胆敢访问根目录！！！")

# ======================================================================================
# 测试结果页面
@app.route('/results', methods=['GET'])
def results():
    return render_template('results.html')


# ========================
# 测试用例页面
@app.route('/test_case', methods=['GET'])
def test_case():
    return render_template('test_case.html')




# 启动Flask应用
if __name__ == '__main__':
    app.run(host='0.0.0.0',debug=True)
#
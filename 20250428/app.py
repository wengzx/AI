from click import prompt
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify,session
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, SubmitField
from wtforms.validators import DataRequired
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
import threading
import time

from datetime import datetime, timedelta

# 引入日志
from loguru import logger
from logger import setup_logging

# 路由扩展 (app.py)
from flask import send_file
from report_service import AllureReportGenerator
from pathlib import Path
from flask import send_from_directory

# 新增报告生成工具类
from jinja2 import Environment, FileSystemLoader
import os
from pytest_runner.pytest_st import run_tests


app = Flask(__name__)

app.config.update({
    'ALLURE_REPORTS_DIR': 'static/reports',
    'ALLURE_RESULTS_DIR': 'data/allure-results'
})

# 初始化报告生成
report_generator = AllureReportGenerator(app)

app.config.from_object('config.Config')
db = SQLAlchemy(app)

app.debug = True  # ← 明确启用调试模式 禁用只需注释

# 初始化日志（在应用上下文创建后调用）
with app.app_context():
    setup_logging(app)



# 定义数据库模型
class TestCase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500))
    test_type = db.Column(db.String(20), nullable=False)  # 'ui' or 'api'
    steps = db.Column(db.Text, nullable=False)  # JSON格式存储步骤
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())


class TestResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey('test_case.id'), nullable=False)
    result = db.Column(db.String(20), nullable=False)  # 'pass', 'fail', 'error'
    details = db.Column(db.Text)
    run_at = db.Column(db.DateTime, server_default=db.func.now())

    case = db.relationship('TestCase', backref=db.backref('results', lazy=True))


class TestReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey('test_case.id'), nullable=False)
    report_path = db.Column(db.String(500))
    generated_at = db.Column(db.DateTime, default=datetime.now)

    case = db.relationship('TestCase', backref=db.backref('reports', lazy=True))



 # 添加 Token 缓存类
class TokenManager:
    _tokens = {}  # 存储所有服务的token {service_name: {token: xxx, expire_time: xxx}}

    @classmethod
    def get_token(cls, service_name):
        """获取有效 Token，自动处理过期"""
        token_info = cls._tokens.get(service_name)
        if token_info and token_info['expire_time'] > datetime.now():
            return token_info['token']
        return None

    @classmethod
    def update_token(cls, service_name, token, expires_in=36000):
        """更新 Token 信息"""
        cls._tokens[service_name] = {
            'token': token,
            'expire_time': datetime.now() + timedelta(seconds=expires_in)
        }
        return token


# 新增报告生成工具类
class ReportGenerator:
    def __init__(self, app):
        self.report_dir = os.path.join(app.root_path, 'static', 'reports')
        self.env = Environment(loader=FileSystemLoader('templates/reports'))

        if not os.path.exists(self.report_dir):
            os.makedirs(self.report_dir)

    def generate_html_report(self, case_name, test_result):
        """生成HTML格式测试报告"""
        template = self.env.get_template('report_template.html')

        # 计算统计信息
        stats = {
            'total': len(test_result['steps']),
            'passed': sum(1 for s in test_result['steps'] if s['status'] == 'pass'),
            'failed': sum(1 for s in test_result['steps'] if s['status'] == 'fail'),
            'error': sum(1 for s in test_result['steps'] if s['status'] == 'error'),
            'duration': sum(s.get('duration', 0) for s in test_result['steps'])
        }

        # 生成唯一文件名
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"{case_name}_{timestamp}.html"
        report_path = os.path.join(self.report_dir, filename)

        # 渲染模板
        html = template.render(
            case_name=case_name,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            stats=stats,
            steps=test_result['steps'],
            overall_status=test_result['status']
        )

        # 保存文件
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html)

        return filename


# 表单定义
class TestCaseForm(FlaskForm):
    name = StringField('用例名称', validators=[DataRequired()])
    description = TextAreaField('用例描述')
    test_type = SelectField('测试类型', choices=[('ui', 'UI测试'), ('api', 'API测试')], validators=[DataRequired()])
    submit = SubmitField('保存')


# 关键字选项
UI_KEYWORDS = [
    ('open_browser', '打开浏览器'),
    ('navigate', '导航到URL'),
    ('click', '点击元素'),
    ('input_text', '输入文本'),
    ('verify_text', '验证文本'),
    ('close_browser', '关闭浏览器')
]

API_KEYWORDS = [
    ('get_token', '获取token'),
    ('send_request', '发送请求'),
    ('verify_status', '验证状态码'),
    ('verify_response', '验证响应内容')

]

# 测试执行调度函数
def execute_test_case(case):
    """统一调度执行测试用例"""
    start_time = datetime.now().timestamp()

    try:
        if case.test_type == 'ui':
            result = execute_ui_test_case(json.loads(case.steps))
        elif case.test_type == 'api':
            result = execute_api_test_case(json.loads(case.steps))
        else:
            raise ValueError(f"未知的测试类型: {case.test_type}")

        return {
            'status': result['status'],
            'steps': result['steps'],
            'start_time': start_time,
            'end_time': datetime.now().timestamp(),
            'case_name': case.name,
            'test_type': case.test_type
        }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'start_time': start_time,
            'end_time': datetime.now().timestamp(),
            'case_name': case.name,
            'test_type': case.test_type
        }



# 辅助函数
def execute_ui_test_case(steps):
    driver = None
    result = {'status': 'pass', 'steps': []}

    try:
        for step in steps:
            step_result = {'step': step, 'status': 'pass', 'message': ''}

            if step['keyword'] == 'open_browser':
                driver = webdriver.Chrome()
                step_result['message'] = '浏览器打开成功'

            elif step['keyword'] == 'navigate':
                driver.get(step['url'])
                step_result['message'] = f'导航到 {step["url"]} 成功'

            elif step['keyword'] == 'click':
                element = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, step['locator'])))
                element.click()
                step_result['message'] = f'点击元素 {step["locator"]} 成功'

            elif step['keyword'] == 'input_text':
                element = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, step['locator'])))
                element.clear()
                element.send_keys(step['text'])
                step_result['message'] = f'输入文本 "{step["text"]}" 到 {step["locator"]} 成功'

            elif step['keyword'] == 'verify_text':
                element = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, step['locator'])))
                actual_text = element.text
                if actual_text != step['expected']:
                    step_result['status'] = 'fail'
                    step_result['message'] = f'文本验证失败，期望: {step["expected"]}, 实际: {actual_text}'
                    result['status'] = 'fail'
                else:
                    step_result['message'] = f'文本验证成功: {actual_text}'

            elif step['keyword'] == 'close_browser':
                if driver:
                    driver.quit()
                step_result['message'] = '浏览器关闭成功'

                result['steps'].append(step_result)

    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        if driver:
            driver.quit()

    return result


def execute_api_test_case(steps):
    result = {'status': 'pass', 'steps': []}
    current_token = None  # 存储当前用例使用的token

    try:
        for step in steps:

            step_result = {'step': step, 'status': 'pass', 'message': ''}
            # print(step)
            # 新增：获取Token步骤
            if step['keyword'] == 'get_token':

                # print(step['url'])
                # print(type(step.get('headers', {})))
                # print(step.get('data', {}))
                # print(type(step.get('data', {})))
                token_response = requests.post(

                    url=step['url'],
                    headers=step.get('headers', {}),
                    # headers=json.loads(step.get('headers', '{}')),
                    json=step.get('data', {})
                    # data = json.loads(step.get('data', '{}'))
                )
                # print(token_response.text)

                token_data = token_response.json()
                token_data=token_data['data']
                # print(token_data)

                current_token = TokenManager.update_token(
                    service_name=step['service_name'],
                    token=token_data[step['token_field']],
                    expires_in=token_data.get('expires_in', 3600)
                )
                step_result['response'] = {'token': current_token}
                result['steps'].append(step_result)
                continue

            # 发送API请求（自动添加Token）
            if step['keyword'] == 'send_request':

                headers = step.get('headers', {})
                # headers = json.loads(step.get('headers', '{}'))

                # print(111)
                # 自动添加Token（如果配置了token_service）
                if step.get('token_service'):

                    token = TokenManager.get_token(step['token_service'])
                    # print(TokenManager._tokens)
                    if token:
                        headers['Authorization'] = f"Bearer {token}"
                        # print(headers)
                    else:
                        step_result['status'] = 'fail'
                        step_result['message'] = f"无法获取 {step['token_service']} 的Token"
                        result['steps'].append(step_result)
                        result['status'] = 'fail'
                        continue

            # if step['keyword'] == 'send_request':
                method = step['method'].lower()
                url = step['url']
                # print(2222)
                # print(step.get('data', '{}'))
                # params = json.loads(step.get('params', '{}'))
                params=step.get('params', '{}')
                # data = json.loads(step.get('data', '{}'))
                data=step.get('data', '{}')
                #
                if method == 'get':
                    # print(33333)
                    # print(type(url))
                    # print(type(headers))
                    # print(type(params))
                    response = requests.get(url, headers=headers, params=params)
                    # print("=====")
                    # print(response.text)

                elif method == 'post':
                    # print(1111)
                    # print(type(headers))
                    # print(type(data))
                    # print(type(url))
                    response = requests.post(url, headers=headers, json=data)
                    # print(response.text)
                elif method == 'put':
                    response = requests.put(url, headers=headers, json=data)
                elif method == 'delete':
                    response = requests.delete(url, headers=headers)
                else:
                    raise ValueError(f'不支持的HTTP方法: {method}')

                step_result['response'] = {
                    'status_code': response.status_code,
                    'headers': dict(response.headers),
                    'body': response.json() if response.content else None
                }
                step_result['message'] = f'请求发送成功，状态码: {response.status_code}'

            elif step['keyword'] == 'verify_status':
                expected_status = int(step['expected_status'])
                actual_status = step_result['response']['status_code']
                if actual_status != expected_status:
                    step_result['status'] = 'fail'
                    step_result['message'] = f'状态码验证失败，期望: {expected_status}, 实际: {actual_status}'
                    result['status'] = 'fail'
                else:
                    step_result['message'] = f'状态码验证成功: {actual_status}'

            elif step['keyword'] == 'verify_response':
                actual_response = step_result['response']['body']
                expected_key = step['key']
                expected_value = step['value']

                if expected_key not in actual_response:
                    step_result['status'] = 'fail'
                    step_result['message'] = f'响应中不存在键: {expected_key}'
                    result['status'] = 'fail'
                elif actual_response[expected_key] != expected_value:
                    step_result['status'] = 'fail'
                    step_result[
                        'message'] = f'响应验证失败，键: {expected_key}, 期望: {expected_value}, 实际: {actual_response[expected_key]}'
                    result['status'] = 'fail'
                else:
                    step_result['message'] = f'响应验证成功: {expected_key} = {expected_value}'

            result['steps'].append(step_result)

    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
    # print(result)
    return result


def run_test_case_in_background(case_id):
    with app.app_context():
        case = TestCase.query.get(case_id)
        if not case:
            return

        # 初始化报告生成器
        report_gen = ReportGenerator(app)

        steps = json.loads(case.steps)

        if case.test_type == 'ui':
            result = execute_ui_test_case(steps)

        else:
            result = execute_api_test_case(steps)

        test_result = TestResult(
            case_id=case.id,
            result=result['status'],
            details=json.dumps(result, ensure_ascii=False, indent=2)
        )

        db.session.add(test_result)
        db.session.commit()

        # 生成测试报告
        report_filename = report_gen.generate_html_report(case.name, result)

        # 保存报告记录
        report = TestReport(
            case_id=case.id,
            report_path=report_filename
        )
        db.session.add(report)
        db.session.commit()


# 路由定义
@app.route('/')
def index():
    try:
        logger.debug("This is a debug message")
        logger.info("This is an info message")
        logger.warning("This is a warning")
    except Exception as e:
        # print(e)
        logger.exception("操作失败")
    ui_cases = TestCase.query.filter_by(test_type='ui').all()
    api_cases = TestCase.query.filter_by(test_type='api').all()
    return render_template('index.html', ui_cases=ui_cases, api_cases=api_cases)


@app.route('/testcases/ui')
def ui_cases():
    cases = TestCase.query.filter_by(test_type='ui').all()
    return render_template('testcases/ui_cases.html', cases=cases)


@app.route('/testcases/api')
def api_cases():
    cases = TestCase.query.filter_by(test_type='api').all()
    return render_template('testcases/api_cases.html', cases=cases)


@app.route('/testcase/new', methods=['GET', 'POST'])
def new_test_case():
    logger.info("进入新建用例流程")
    form = TestCaseForm()

    if form.validate_on_submit():
        case = TestCase(
            name=form.name.data,
            description=form.description.data,
            test_type=form.test_type.data,
            steps='[]'
        )
        db.session.add(case)
        db.session.commit()
        logger.success("成功创建用例 ID: {}", case.id)
        return redirect(url_for('edit_test_case', case_id=case.id))
    return render_template('testcases/edit_case.html', form=form, keywords=[], steps=[], is_new=True)


@app.route('/testcase/<int:case_id>/edit', methods=['GET', 'POST'])
def edit_test_case(case_id):
    case = TestCase.query.get_or_404(case_id)
    form = TestCaseForm(obj=case)

    # 将TestCase对象转换为字典
    case_data = {
        'id': case.id,
        'name': case.name,
        'description': case.description,
        'test_type': case.test_type,
        'created_at': case.created_at.isoformat() if case.created_at else None,
        'updated_at': case.updated_at.isoformat() if case.updated_at else None
    }

    # 确保 steps 被正确解析
    steps = json.loads(case.steps) if case.steps else []
    keywords = UI_KEYWORDS if case.test_type == 'ui' else API_KEYWORDS

    if form.validate_on_submit():
        form.populate_obj(case)
        db.session.commit()
        flash('用例信息已更新', 'success')
        return redirect(url_for('edit_test_case', case_id=case.id))

    return render_template('testcases/edit_case.html', form=form, case=case_data, keywords=keywords, steps=steps)

# 删除用例
@app.route('/testcase/<int:case_id>', methods=['DELETE'])
def delete_test_case(case_id):
    try:
        # 删除关联的测试结果
        TestResult.query.filter_by(case_id=case_id).delete()

        # 删除测试用例
        case = TestCase.query.get_or_404(case_id)
        db.session.delete(case)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'用例 "{case.name}" 已删除'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'删除失败: {str(e)}'
        }), 500


@app.route('/testcase/<int:case_id>/add_step', methods=['POST'])
def add_test_step(case_id):
    case = TestCase.query.get_or_404(case_id)
    step_data = request.get_json()

    steps = json.loads(case.steps) if case.steps else []
    steps.append(step_data)

    case.steps = json.dumps(steps, ensure_ascii=False)
    db.session.commit()

    return jsonify({'success': True})


@app.route('/testcase/<int:case_id>/update_step/<int:step_index>', methods=['PUT'])
def update_test_step(case_id, step_index):
    case = TestCase.query.get_or_404(case_id)
    step_data = request.get_json()

    steps = json.loads(case.steps)
    if 0 <= step_index < len(steps):
        steps[step_index] = step_data
        case.steps = json.dumps(steps, ensure_ascii=False)
        db.session.commit()
        return jsonify({'success': True})

    return jsonify({'success': False, 'error': 'Invalid step index'}), 400


@app.route('/testcase/<int:case_id>/delete_step/<int:step_index>', methods=['DELETE'])
def delete_test_step(case_id, step_index):
    case = TestCase.query.get_or_404(case_id)

    steps = json.loads(case.steps)
    if 0 <= step_index < len(steps):
        del steps[step_index]
        case.steps = json.dumps(steps, ensure_ascii=False)
        db.session.commit()
        return jsonify({'success': True})

    return jsonify({'success': False, 'error': 'Invalid step index'}), 400

@app.route('/testcase/<int:case_id>/run', methods=['POST'])
def run_test_case(case_id):
    case = TestCase.query.get_or_404(case_id)

    # 执行测试
    result = run_tests(
        test_case=case,
        test_type=case.test_type
    )
    print(9999)
    print(result)
    # 保存测试结果
    # test_result = TestResult(
    #     case_id=case.id,
    #     result='pass' if result['returncode'] == 0 else 'fail',
    #     details=json.dumps({
    #         'report': result['report_path'],
    #         'logs': result['stdout']
    #     })
    # )
    # db.session.add(test_result)
    # db.session.commit()

    # return jsonify({
    #     'success': True,
    #     'report_url': url_for('view_report', path=result['report_path'])
    # })
    # case = TestCase.query.get_or_404(case_id)
    # results = TestResult.query.filter_by(case_id=case_id).order_by(TestResult.run_at.desc()).all()
    return render_template('results/view_results.html', path=result['report_path'])

@app.route('/report/<path:path>')
def view_report(path):
    print(2222)
    return send_from_directory('test_reports/html', path)
    # return send_from_directory(app.config['ALLURE_REPORTS_DIR'], report_path)


@app.route('/testcase/<int:case_id>/results')
def view_test_results(case_id):
    case = TestCase.query.get_or_404(case_id)
    results = TestResult.query.filter_by(case_id=case_id).order_by(TestResult.run_at.desc()).all()
    return render_template('results/view_results.html', case=case, results=results)


@app.route('/testcase/<int:case_id>/result/<int:result_id>')
def view_result_details(case_id, result_id):
    result = TestResult.query.get_or_404(result_id)
    details = json.loads(result.details)
    return render_template('results/result_details.html', result=result, details=details)


# @app.route('/testcase/<int:case_id>/report', methods=['POST'])
# def generate_report(case_id):
#     """触发报告生成"""
#     report_id = report_generator.generate_report(case_id)
#     # report_path = f"../../static/reports/{report_id}/index.html"  直接
#
#     if report_id:
#         aa = url_for('view_report', report_id=report_id)
#         print(aa)
#         return jsonify({
#             "success": True,
#             "report_url": url_for('view_report', report_id=report_id)
#             # "report_url":report_path  直接
#
#         })
#
#
#     return jsonify({"success": False, "error": "报告生成失败"}), 500
#
# @app.route('/reports/<report_id>')
# def view_report(report_id):
#     """查看报告"""
#     report_path = f"/{report_id}/index.html"
#     return send_from_directory(app.config['ALLURE_REPORTS_DIR'], report_path)
#
# @app.route('/reports')
# def list_reports():
#     """列出所有报告"""
#     reports = []
#     reports_dir = Path(app.config['ALLURE_REPORTS_DIR'])
#     for dir in reports_dir.iterdir():
#         if dir.is_dir():
#             reports.append({
#                 "id": dir.name,
#                 "date": datetime.strptime(dir.name, "%Y%m%d%H%M%S").isoformat(),
#                 "url": url_for('view_report', report_id=dir.name)
#             })
#     return jsonify(reports)




@app.route('/case/<int:case_id>/reports')
def case_reports(case_id):
    case = TestCase.query.get_or_404(case_id)
    return render_template('reports/list.html', case=case)

@app.route('/report/delete/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    report = TestReport.query.get_or_404(report_id)
    try:
        # 删除文件
        report_path = os.path.join(app.static_folder, 'reports', report.report_path)
        if os.path.exists(report_path):
            os.remove(report_path)
        # 删除数据库记录
        db.session.delete(report)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500




# 初始化数据库
@app.before_first_request
def create_tables():
    db.create_all()


if __name__ == '__main__':
    app.run(debug=True)
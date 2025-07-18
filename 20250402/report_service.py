import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from subprocess import run
import time


class AllureReportGenerator:
    def __init__(self, app):
        self.app = app
        self.reports_dir = Path(app.config.get('ALLURE_REPORTS_DIR', 'reports'))
        self.results_dir = Path(app.config.get('ALLURE_RESULTS_DIR', 'allure-results'))

        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def _create_allure_case(self, test_case, test_result):
        """将数据库记录转换为 Allure 格式"""
        case_id = test_case.id
        start_time = test_result.run_at.timestamp() * 1000
        status = "passed" if test_result.result == "passed" else "failed"

        return {
            "name": test_case.name,
            "start": int(start_time),
            "stop": int(start_time + 1000),  # 根据实际执行时间调整
            "uuid": str(uuid.uuid4()),
            "status": status,
            "steps": self._parse_steps(test_result),
            "description": test_case.description,
            "links": [],
            "labels": [
                {"name": "framework", "value": "Flask-Test-Platform"},
                {"name": "test_type", "value": test_case.test_type}
            ]
        }

    def _parse_steps(self, test_result):
        """解析测试步骤"""
        try:
            details = json.loads(test_result.details)
            return [{
                "name": step['step']['keyword'],
                "status": step['status'],
                "start": int(time.time() * 1000),  # 需要实际时间戳
                "stop": int((time.time() + 0.5) * 1000),
                "parameters": [],
                "attachments": self._create_attachments(step)
            } for step in details.get('steps', [])]
        except Exception as e:
            self.app.logger.error(f"解析步骤失败: {str(e)}")
            return []

    def _create_attachments(self, step):
        """创建附件（日志/截图）"""
        attachments = []
        if 'message' in step:
            attachments.append({
                "name": "step-log",
                "type": "text/plain",
                "source": step['message']
            })
        return attachments

    def generate_report(self, case_id):

        """生成测试报告"""
        # 获取测试数据
        from app import TestCase, TestResult  # 延迟导入避免循环依赖
        case = TestCase.query.get(case_id)
        result = TestResult.query.filter_by(case_id=case_id).order_by(TestResult.run_at.desc()).first()

        # 生成 Allure 结果文件
        report_data = self._create_allure_case(case, result)
        # print(report_data)

        result_file = self.results_dir / f"result_{case_id}.json"
        with open(result_file, 'w', encoding='utf-8') as f:
            print("report_data:"+str(report_data))
            json.dump(report_data, f, ensure_ascii=False)

        # print(self.reports_dir)
        # print(self.results_dir)

        # 创建必要目录
        # 生成 HTML 报告
        report_id = datetime.now().strftime("%Y%m%d%H%M%S")
        report_path = self.reports_dir / report_id
        cmd = [
            "allure",
            "generate",
            str(self.results_dir),
            "-o",
            str(report_path),
            "--clean"
        ]

        try:
            run(cmd,
                check=True,
                shell=True # Windows 需要启用 shell 模式
                )
            return report_id
        except Exception as e:
            self.app.logger.error(f"生成报告失败: {str(e)}")
            return None
import os
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime

from pandas.core.interchange.from_dataframe import primitive_column_to_ndarray

from .test_template import generate_test_script


def run_tests(test_case, test_type):

    """执行测试并生成报告"""
    # 生成临时测试文件
    # with tempfile.TemporaryDirectory() as tmp_dir:
    # 1. 生成测试脚本
    test_content = generate_test_script(test_case, test_type)
    # test_file = Path(tmp_dir) / "test_api_ui.py"
    test_file = Path("test_reports/test_js") / "test_api_ui.py"
    test_file.write_text(test_content, encoding="utf-8")



    # 2. 执行 pytest
    allure_results = Path("test_reports/results") / datetime.now().strftime("%Y%m%d%H%M%S")
    report_dir = Path("test_reports/html") / datetime.now().strftime("%Y%m%d%H%M%S")
    #
    cmd = [
        "pytest",
        str(test_file),
        f"--alluredir={allure_results}",
        "--clean-alluredir"
    ]
    print(cmd)
    result = subprocess.run(
        cmd,
        # capture_output=True,
        # text=True,
        # encoding="utf-8",
        # check=True,
        shell=True
    )
    print("标准输出:", result.stdout)

    # 3. 生成 Allure 报告
    # if allure_results.exists():
    #     print(2333)

        # os.makedirs(report_dir, exist_ok=True)
    cmd2=[ "allure",
        "generate",
        str(allure_results),
        "-o",
        str(report_dir),
        "--clean"]
    print(cmd2)

    try:
        result = subprocess.run( cmd2,shell=True)
        print(result.stdout)
        print(8888)
    except subprocess.CalledProcessError as e:
        print('Failed to run command:', e)
    #     subprocess.run(
    #         cmd2,
    #
    #         shell=True
    #     )



    return {
        # "returncode": result.returncode,
        # "stdout": result.stdout,
        # "stderr": result.stderr,
        "report_path": str(report_dir / "index.html")

    }




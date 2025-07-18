
import subprocess


def zhixing():
    cmd = [
                "pytest",
                './test_allure.py',
                f"--alluredir=./allure-results",
                "--clean-alluredir"
            ]
    cmd2 = [
        "allure",
        "generate",
        "./allure-results",
        "-o",
        "./allure-reports",
        "--clean"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, shell=True)
        report = subprocess.run( cmd2,capture_output=True, text=True, check=True,shell=True)
        print(result.stdout)
        print(report.stdout)
        print(222222)
    except subprocess.CalledProcessError as e:
        print('Failed to run command:', e)

    return {"adsa":"asdasdasd"}
def generate_test_script(test_case, test_type):
    """根据测试用例生成 pytest 测试脚本"""
    base_template = """
import allure
import pytest
from selenium import webdriver
import requests

class TestGeneratedCases:

    @allure.feature("Generated Tests")
    @allure.story("Test Case: {case_name}")
    def test_generated_case(self):
        {setup_code}

        # 执行测试步骤
        {steps_code}

        {teardown_code}
"""

    setup_template = {
        "ui": "with webdriver.Chrome() as driver:",
        "api": "session = requests.Session()"
    }

    step_templates = {
        "ui": {
            "open_browser": "driver = webdriver.Chrome()",
            "navigate": "driver.get('{url}')",
            "click": "driver.find_element('xpath', '{locator}').click()",
            "input_text": "driver.find_element('xpath', '{locator}').send_keys('{text}')",
            # 其他UI关键字...
        },
        "api": {
            "send_request": """
        response = session.request(
            method="{method}",
            url="{url}",
            headers={headers},
            params={params},
            json={data}
        )
        assert response.status_code == 200
            """,
            # 其他API关键字...
            "get_token": """
        response = session.request(
                 method="{method}",
                 url="{url}",
                 headers={headers},
                 params={params},
                 json={data}
                 )
        assert response.status_code == 200
                     """
        }
    }

    test_case.steps=eval(test_case.steps)
    # print(type(test_case.steps))
    steps_code = []
    for step in test_case.steps:
        print(step)
        # print(step_templates[test_type])
        template = step_templates[test_type].get(step['keyword'], "")
        print(template)
        if template:
            steps_code.append(template.format(**step))


    # print(test_case.name)
    # print(setup_template[test_type])
    # print(steps_code)

    return base_template.format(
        case_name=test_case.name,
        setup_code=setup_template[test_type],
        steps_code="\n".join(steps_code),
        teardown_code="driver.quit()" if test_type == "ui" else ""
    )
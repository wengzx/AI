import pytest
import allure

@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    config.option.allure_report_dir = "test_reports/results"

@pytest.fixture(autouse=True)
def attach_screenshot(request):
    yield
    if request.node.rep_call.failed and 'driver' in request.fixturenames:
        driver = request.getfixturevalue('driver')
        allure.attach(
            driver.get_screenshot_as_png(),
            name="screenshot",
            attachment_type=allure.attachment_type.PNG
        )
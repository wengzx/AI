import time

import pytest
import allure
from selenium.webdriver.common.by import By


@allure.feature("网站登录测试")
class TestLogin:
    @allure.story("登录成功场景")
    @allure.title("使用正确的用户名和密码登录")
    def test_login_success(self, browser):
        # 访问登录页面
        # 华测图书屋的页面登录地址
        browser.get("https://www.baidu.com/")

        # 输入用户名和密码
        # 16866668888和123456
        username = browser.find_element(By.ID, "kw")
        # password = browser.find_element(By.ID, "su")
        username.send_keys("fastapi")
        # password.send_keys("123456")

        # 点击登录按钮
        login_button = browser.find_element(By.ID, "su")
        login_button.click()
        time.sleep(3)
        # 验证是否跳转到主页
        # assert "dashboard" in browser.current_url
        assert browser.find_element(By.XPATH, '//*[@id="1"]/div/div/div/div[1]/div/h3/a/div/div/p/span/span/span/em').text =='FastAPI'
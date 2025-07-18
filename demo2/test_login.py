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
        browser.get("http://novel.hctestedu.com/user/login.html")

        # 输入用户名和密码
        # 16866668888和123456
        username = browser.find_element(By.ID, "txtUName")
        password = browser.find_element(By.ID, "txtPassword")
        username.send_keys("16866668888")
        password.send_keys("123456")

        # 点击登录按钮
        login_button = browser.find_element(By.XPATH, '//*[@id="btnLogin"]')
        login_button.click()
        time.sleep(3)
        # 验证是否跳转到主页
        # assert "dashboard" in browser.current_url
        assert browser.find_element(By.XPATH, '//*[@id="headerUserInfo"]/span/a[1]').text =='16866668888'
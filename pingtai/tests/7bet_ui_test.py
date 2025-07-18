import unittest

from click import password_option
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time


class UITest(unittest.TestCase):

    def setUp(self):
        # 初始化 WebDriver
        self.driver = webdriver.Edge()

    def test_example(self):
        driver = self.driver
        # 打开一个示例网站（请替换为实际测试网址）
        driver.get('https://www.google.com')

        time.sleep(2)  # Wait for the page to load

        # Perform Google search
        search_box = driver.find_element(By.NAME, "q")
        search_box.send_keys("Selenium Python")
        search_box.send_keys(Keys.RETURN)
        time.sleep(2)  # Wait for search results to load

        # Fetch search result titles
        results = driver.find_elements(By.XPATH, "//h3")
        titles = [result.text for result in results if result.text.strip() != '']

        print("Top 5 Search Results:")
        for title in titles[:5]:
            print(title)


        # 测试一些页面行为
        self.assertIn("Example Domain", driver.title)

        elem = driver.find_element(By.TAG_NAME, "h1")
        self.assertEqual("Example Domain", elem.text)


    def test_7bet(self):
        driver = self.driver
        # 打开一个示例网站（请替换为实际测试网址）
        driver.get('https://www.7.bet/home')

        time.sleep(5)  # Wait for the page to load

        # 关闭充值奖励弹窗
        reward_close=driver.find_element(By.XPATH,"/html/body/div[1]/div/div[3]/div[2]/div[1]/img")
        reward_close.click()

        # 登录
        time.sleep(5)
        login_button = driver.find_element(By.XPATH, "/html/body/div[1]/div/div[1]/section/header/div[2]/div/div[2]/div[2]/button[1]")
        login_button.click()

        # 输入邮箱
        time.sleep(2)
        username=driver.find_element(By.XPATH,"/html/body/div[1]/div/div[2]/div[2]/div[1]/div/div[1]/div[2]/div[1]/div/form/div[1]/input")
        username.send_keys("1294424625@qq.com")

        # 输入密码
        time.sleep(2)
        password=driver.find_element(By.XPATH,"/html/body/div[1]/div/div[2]/div[2]/div[1]/div/div[1]/div[2]/div[1]/div/form/div[2]/div/input")
        password.send_keys("weng123456")

        # 点击
        time.sleep(5)
        sign_in_button=driver.find_element(By.XPATH,"/html/body/div[1]/div/div[2]/div[2]/div[1]/div/div[1]/div[2]/div[1]/div/form/div[4]/button")
        sign_in_button.click()

        self.assertIn("Example Domain", driver.title)


    def tearDown(self):
        # 关闭浏览器
        self.driver.quit()

if __name__ == "__main__":
    unittest.main()

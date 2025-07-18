import unittest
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



    def tearDown(self):
        # 关闭浏览器
        self.driver.quit()

if __name__ == "__main__":
    unittest.main()


import allure
import pytest
from selenium import webdriver
import requests

class TestGeneratedCases:

    @allure.feature("Generated Tests")
    @allure.story("Test Case: login")
    def test_generated_case(self):
        session = requests.Session()

        # 执行测试步骤
        
        response = session.request(
            method="POST",
            url="http://127.0.0.1:8000/login/",
            headers={},
            params={},
            json={'password': 'asdas', 'username': 'dasda'}
        )
        assert response.status_code == 200
            

        

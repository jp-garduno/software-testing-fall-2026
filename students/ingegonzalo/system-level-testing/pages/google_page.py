from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait 
from selenium.webdriver.support import expected_conditions as EC

class GooglePage:
    
    def __init__(self, driver):
        self.driver = driver
        self.search_box_locator = (By.NAME, "q")
        self.search_button_locator = (By.NAME, "btnK")

    def enter_search_query(self, query):
        search_box = WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located(self.search_box_locator)
        )
        search_box.clear()
        search_box.send_keys(query)

    def click_search_button(self):
        search_button = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable(self.search_button_locator)
        )
        search_button.click()
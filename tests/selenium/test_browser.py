import os
import unittest
from time import sleep

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

# The pipeline points these at the freshly built site; locally the defaults
# match `bun run preview`.
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8787").rstrip("/")
DELAY = float(os.environ.get("DELAY", "1"))
HEADLESS = os.environ.get("HEADLESS", "1") != "0"


def build_driver():
    options = Options()
    if HEADLESS:
        options.add_argument("--headless=new")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1440,900")
    driver = webdriver.Chrome(options=options)
    driver.set_window_size(1440, 900)
    driver.implicitly_wait(10)
    return driver


class MMSBrowserTests(unittest.TestCase):
    def setUp(self):
        self.driver = build_driver()
        self.addCleanup(self.driver.quit)
        self.driver.get(BASE_URL + "/home")
        self.driver.add_cookie({"name": "PARAGLIDE_LOCALE", "value": "en", "path": "/"})

    def tearDown(self):
        sleep(DELAY)

    def open_page(self, path):
        self.driver.get(BASE_URL + path)
        self.driver.find_element(By.CSS_SELECTOR, 'main[data-browser-ready="true"]')
        sleep(DELAY)

    def test_home_redirect(self):
        self.driver.get(BASE_URL + "/")
        self.open_page("/home")
        self.assertEqual(self.driver.current_url, BASE_URL + "/home")
        link = self.driver.find_element(By.CSS_SELECTOR, 'a[href="/members"]')
        self.assertTrue(link.is_displayed())

    def test_member_profile(self):
        self.open_page("/members")
        title = self.driver.find_element(By.CSS_SELECTOR, "main h1")
        self.assertEqual(title.text, "Member Directory")

        self.driver.find_element(By.CSS_SELECTOR, 'a[href="/members/SCSC0001"]').click()
        sleep(DELAY)
        self.assertEqual(self.driver.current_url, BASE_URL + "/members/SCSC0001")
        self.driver.find_element(By.CSS_SELECTOR, 'a[href="/members/SCSC0001/edit"]').click()
        sleep(DELAY)
        self.assertEqual(self.driver.current_url, BASE_URL + "/members/SCSC0001/edit")
        field = self.driver.find_element(By.CSS_SELECTOR, 'form input:not([type="hidden"])')
        self.assertTrue(field.is_displayed())

    def test_member_search(self):
        self.open_page("/members")
        members = self.driver.find_elements(By.CSS_SELECTOR, 'tbody a[href^="/members/"]')
        self.assertGreater(len(members), 1)
        search = self.driver.find_element(
            By.CSS_SELECTOR, 'input[aria-label="Search member ID, name, or pinyin"]'
        )
        search.send_keys("SCSC0001")
        WebDriverWait(self.driver, 10).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, 'tbody a[href^="/members/"]')) == 1
        )
        results = self.driver.find_elements(By.CSS_SELECTOR, 'tbody a[href^="/members/"]')
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].get_attribute("href"), BASE_URL + "/members/SCSC0001")

    def test_invalid_card_download_reports_error(self):
        self.open_page("/members/card-download")
        self.driver.find_element(By.CSS_SELECTOR, "form input").send_keys("invalid-number")
        sleep(DELAY)
        self.driver.find_element(By.CSS_SELECTOR, 'form button[type="submit"]').click()
        error = WebDriverWait(self.driver, 15).until(
            lambda d: d.find_element(By.CSS_SELECTOR, '[role="alert"]')
        )
        self.assertTrue(error.is_displayed())
        self.assertTrue(error.text.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2, failfast=True)

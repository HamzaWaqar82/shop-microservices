"""Shared set-up: one headless browser per test, and a screenshot of each failure."""
import os
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


@pytest.fixture
def base_url():
    return os.environ.get("BASE_URL", "http://web:5000")


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.binary_location = "/usr/bin/chromium"
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1100,800")
    browser = webdriver.Chrome(
        service=Service("/usr/bin/chromedriver"), options=options
    )
    browser.set_page_load_timeout(30)
    yield browser
    browser.quit()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """When a test fails, save what the browser was showing."""
    report = yield
    if report.when == "call" and report.failed and "driver" in item.funcargs:
        folder = Path("/reports/screenshots")
        folder.mkdir(parents=True, exist_ok=True)
        item.funcargs["driver"].save_screenshot(str(folder / f"{item.name}.png"))
    return report

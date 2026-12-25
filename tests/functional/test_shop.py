"""Functional tests: a real browser uses the shop the way a customer would."""
import uuid

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait


def stock_of(driver, name):
    row = driver.find_element(By.XPATH, f"//table[@id='products']//tr[td='{name}']")
    return int(row.find_element(By.CLASS_NAME, "stock").text)


def place_order(driver, customer, product, quantity):
    driver.find_element(By.ID, "customer").send_keys(customer)
    Select(driver.find_element(By.ID, "product")).select_by_visible_text(product)
    field = driver.find_element(By.ID, "quantity")
    field.clear()
    field.send_keys(str(quantity))
    driver.find_element(By.ID, "order").click()


def message(driver, element_id):
    return WebDriverWait(driver, 10).until(
        lambda d: d.find_element(By.ID, element_id)
    ).text


def test_home_page_lists_the_products(driver, base_url):
    """web -> catalog -> database"""
    driver.get(base_url)
    assert driver.title == "Mini Shop"
    assert "Wireless mouse" in driver.find_element(By.ID, "products").text


def test_order_is_saved_and_lowers_the_stock(driver, base_url):
    """web -> orders -> catalog -> database"""
    customer = f"Customer {uuid.uuid4().hex[:6]}"
    driver.get(base_url)
    before = stock_of(driver, "Wireless mouse")

    place_order(driver, customer, "Wireless mouse", 2)

    assert "was placed" in message(driver, "placed")
    first_order = driver.find_element(By.XPATH, "//table[@id='orders']//tr[2]").text
    assert customer in first_order
    assert "6400" in first_order
    driver.get(base_url)
    assert stock_of(driver, "Wireless mouse") == before - 2


def test_order_above_the_stock_is_refused(driver, base_url):
    driver.get(base_url)
    before = stock_of(driver, "Webcam")
    place_order(driver, "Too many", "Webcam", before + 1)
    assert message(driver, "error") == "Not enough stock"
    assert stock_of(driver, "Webcam") == before


def test_order_without_a_name_is_refused(driver, base_url):
    driver.get(base_url)
    place_order(driver, "", "USB-C hub", 1)
    assert message(driver, "error") == "Please enter your name"


def test_menu_opens_both_pages(driver, base_url):
    driver.get(base_url)
    driver.find_element(By.LINK_TEXT, "Orders").click()
    assert driver.find_element(By.TAG_NAME, "h1").text == "Latest orders"
    driver.find_element(By.LINK_TEXT, "Products").click()
    assert driver.find_element(By.TAG_NAME, "h1").text == "Products"

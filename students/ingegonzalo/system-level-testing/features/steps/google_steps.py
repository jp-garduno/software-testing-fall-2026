from behave import given, when, then
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

@given("estoy en google.com")
def step_open_google(context):
    # options = Options()
    # options.add_argument("--disable-blink-features=AutomationControlled")
    # context.browser = webdriver.Chrome(options=options)
    context.browser.get("https://www.google.com")
    time.sleep(2)  # Espera para que la página cargue completamente


@when('escribo "{texto}" en el buscador')
def step_type_search(context, texto):
    wait = WebDriverWait(context.browser, 10)
    box = wait.until(EC.element_to_be_clickable((By.NAME, "q")))
    box.send_keys(texto)
    context.search_box = box
    time.sleep(1)  # Espera para que el texto se escriba completamente


@when("yo presiono enter")
def step_press_enter(context):
    context.search_box.send_keys(Keys.ENTER)
    time.sleep(2)  # Espera para que los resultados de búsqueda se carguen


@then("ver los resultados")
def step_see_results(context):
    wait = WebDriverWait(context.browser, 10)
    wait.until(EC.url_contains("search"))
    assert "Python" in context.browser.current_url
    time.sleep(2)  # Espera para que los resultados de búsqueda se muestren completamente
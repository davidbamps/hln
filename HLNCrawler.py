from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import json
from datetime import datetime
import time

def wait_for_element(driver, locator, timeout=30):
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable(locator)
        )
        return element
    except TimeoutException:
        print(f"Element with {locator} not found or not clickable within {timeout} seconds")
        return None

def scrape_hln():
    print("Starting scrape_hln function")
    options = Options()
    # options.add_argument("--headless")  # Uncomment for headless mode
    service = Service('C:\\ChromeDriver\\chromedriver-win64\\chromedriver.exe', log_path="chromedriver.log")
    try:
        print("Attempting to initialize WebDriver")
        driver = webdriver.Chrome(service=service, options=options)
        print("WebDriver successfully initialized")
    except Exception as e:
        print(f"Failed to initialize WebDriver: {e}")
        return []

    try:
        url = "https://www.hln.be/net-binnen"
        print(f"Getting URL: {url}")
        driver.get(url)
        print("URL loaded")

        # Wait for the consent page to load (detected by shadow DOM host)
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.ID, "pg-host-shadow-root"))
        )
        print("Consent page shadow DOM host detected")

        # Access the shadow DOM and click the "Akkoord" button
        try:
            # Perform querySelector within JavaScript
            button = driver.execute_script("""
                var shadow = document.querySelector('#pg-host-shadow-root').shadowRoot;
                if (shadow) {
                    var locators = [
                        'button[id="pg-accept-btn"]',
                        'button[class*="pg-btn-primary"]',
                        'button:not(:empty)'
                    ];
                    for (var locator of locators) {
                        var btn = shadow.querySelector(locator);
                        if (btn && btn.innerText.includes('Akkoord')) {
                            return btn;
                        }
                    }
                }
                return null;
            """)
            if button:
                driver.execute_script("arguments[0].click()", button)
                print("Akkoord button clicked")
            else:
                print("Could not find 'Akkoord' button in shadow DOM, using fallback")
                # Fallback: Try broader JavaScript click
                driver.execute_script("""
                    var shadow = document.querySelector('#pg-host-shadow-root').shadowRoot;
                    if (shadow) {
                        var btn = shadow.querySelector('button:not(:empty)');
                        if (btn && btn.innerText.includes('Akkoord')) btn.click();
                    }
                """)
                print("JavaScript fallback click executed")
        except Exception as e:
            print(f"Error accessing shadow DOM: {e}")

        # Wait for redirect to the main page
        WebDriverWait(driver, 30).until(
            EC.url_contains("www.hln.be")
        )
        print("Redirect to main page detected")

        # Wait for page to fully load and debug current URL
        time.sleep(5)  # Give time for JavaScript to render articles
        print(f"Current URL after redirect: {driver.current_url}")

        # Try to find articles with multiple strategies
        wait_for_element(driver, (By.TAG_NAME, 'article'), timeout=10)
        articles = driver.find_elements(By.XPATH, "//article//a[contains(@class, 'teaser')]")
        if not articles:
            print("No articles found with initial XPath, trying alternative locators")
            # Alternative locators
            articles = driver.find_elements(By.XPATH, "//a[contains(@class, 'teaser')]")  # Try all links with 'teaser' class
            if not articles:
                articles = driver.find_elements(By.TAG_NAME, 'a')  # Fallback to all links
                print(f"Fallback to all links, found {len(articles)} links")

        print(f"Number of articles found: {len(articles)}")

        data = []
        for article in articles:
            title = article.get_attribute('title') or article.text.strip()
            if title:
                data.append({
                    'title': title,
                    'description': '',  # Add logic for description if available
                    'timestamp': datetime.now().isoformat()
                })
        return data
    except Exception as e:
        print(f"Exception in scrape_hln: {e}")
    finally:
        driver.quit()
    return []

def save_to_json(data, filename='hln_articles.json'):
    try:
        with open(filename, 'r') as file:
            existing_data = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        existing_data = []
    except Exception as e:
        print(f"Error reading existing JSON file: {e}")
        return

    existing_titles = {article['title'] for article in existing_data}
    new_articles = [article for article in data if article['title'] not in existing_titles]
    all_data = existing_data + new_articles

    try:
        with open(filename, 'w') as file:
            json.dump(all_data, file, indent=2)
    except Exception as e:
        print(f"Error writing to JSON file: {e}")

def main():
    try:
        articles = scrape_hln()
        if articles:
            save_to_json(articles)
            print(f"Scraped and saved {len(articles)} new articles.")
            print(f"Data to be saved: {articles}")
        else:
            print("No new articles found or error occurred.")
    except Exception as e:
        print(f"An unexpected error occurred in the main function: {e}")

if __name__ == "__main__":
    main()
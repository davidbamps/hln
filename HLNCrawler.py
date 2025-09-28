from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

import json
import time
from datetime import datetime

def wait_for_element(driver, locator, timeout=10):
    try:
        element = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located(locator)
        )
        return element
    except TimeoutException:
        print(f"Element with {locator} not found within {timeout} seconds")
        return None

def scrape_hln():
    print("Starting scrape_hln function")
    options = Options()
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

        # Try to find and click the accept button
        locator = (By.XPATH, "//button[contains(text(), 'Akkoord')]")
        accept_button = wait_for_element(driver, locator, timeout=5)
        if accept_button:
            accept_button.click()
            print("Accept button clicked")
        else:
            print("Could not find or click the accept button.")
            return []

        # After clicking the button, wait for the articles to load
        wait_for_element(driver, (By.TAG_NAME, 'a'))

        articles = driver.find_elements(By.XPATH, "/html/body/main/section/section/div[1]/a[2]")
        print(f"Number of articles found: {len(articles)}")

        data = []
        for article in articles:
            title = article.get_attribute('title')
            if title:
                data.append({
                    'title': title,
                    'description': '',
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
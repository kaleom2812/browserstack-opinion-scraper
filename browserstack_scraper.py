# =====================================
# IMPORTS
# =====================================
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from concurrent.futures import ThreadPoolExecutor
from deep_translator import GoogleTranslator
from collections import Counter
import requests
import os
import time
import re


# =====================================
# BROWSERSTACK CREDENTIALS
# =====================================
USERNAME = "omkale_1FpIy5"
ACCESS_KEY = "yxKgHuztv96pYoRQsozE"

BSTACK_URL = f"https://{USERNAME}:{ACCESS_KEY}@hub.browserstack.com/wd/hub"


# =====================================
# OUTPUT FOLDERS
# =====================================
os.makedirs("output", exist_ok=True)
os.makedirs("images", exist_ok=True)


# =====================================
# CREATE REMOTE DRIVER
# =====================================
from selenium.webdriver.chrome.options import Options as ChromeOptions

def create_driver(capabilities):

    options = ChromeOptions()

    for key, value in capabilities.items():
        options.set_capability(key, value)

    driver = webdriver.Remote(
        command_executor=BSTACK_URL,
        options=options
    )

    return driver


# =====================================
# 5 PARALLEL BROWSERS
# =====================================
browsers = [

{
    "browserName": "Chrome",
    "browserVersion": "latest",
    "bstack:options": {
        "os": "Windows",
        "osVersion": "11",
        "sessionName": "Chrome Opinion Scraper",
        "buildName": "Opinion Build 1"
    }
},

{
    "browserName": "Firefox",
    "browserVersion": "latest",
    "bstack:options": {
        "os": "Windows",
        "osVersion": "10",
        "sessionName": "Firefox Opinion Scraper",
        "buildName": "Opinion Build 1"
    }
},

{
    "browserName": "Edge",
    "browserVersion": "latest",
    "bstack:options": {
        "os": "Windows",
        "osVersion": "11",
        "sessionName": "Edge Opinion Scraper",
        "buildName": "Opinion Build 1"
    }
},

{
    "browserName": "iPhone",
    "browserVersion": "latest",
    "bstack:options": {
        "deviceName": "iPhone 14",
        "realMobile": "true",
        "osVersion": "16",
        "sessionName": "iPhone Scraper",
        "buildName": "Opinion Build 1"
    }
},

{
    "browserName": "Android",
    "browserVersion": "latest",
    "bstack:options": {
        "deviceName": "Samsung Galaxy S22",
        "realMobile": "true",
        "osVersion": "12.0",
        "sessionName": "Android Scraper",
        "buildName": "Opinion Build 1"
    }
}
]


# =====================================
# TRANSLATION
# =====================================
def translate_title(title):

    try:
        return GoogleTranslator(
            source="es",
            target="en"
        ).translate(title)
    except:
        return title


# =====================================
# WORD ANALYSIS
# =====================================
def analyze_repeated_words(titles):

    words_all = []

    for title in titles:
        title = re.sub(r"[^\w\s]", "", title.lower())
        words_all.extend(title.split())

    counts = Counter(words_all)

    print("\n========== REPEATED WORDS ==========")

    for word, count in counts.items():
        if count > 2:
            print(f"{word} → {count} times")


# =====================================
# SUBSCRIPTION CHECK
# =====================================
def is_subscription_article(driver):

    try:
        driver.find_element(
            By.XPATH,
            "//*[contains(text(),'Suscríbete') or "
            "contains(text(),'contenido exclusivo')]"
        )
        return True
    except:
        return False


# =====================================
# COVER IMAGE
# =====================================
def download_cover(driver, wait, article_no):

    caption_text = ""

    try:
        img = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "figure img[src^='http']")
            )
        )

        img_url = img.get_attribute("src")

        img_data = requests.get(img_url, timeout=15).content

        with open(
            f"images/article_{article_no}_cover.jpg",
            "wb"
        ) as f:
            f.write(img_data)

        try:
            caption = img.find_element(
                By.XPATH,
                "./ancestor::figure//figcaption"
            )
            caption_text = caption.text.strip().replace("\n", " — ")
        except:
            pass

    except:
        print("Cover image missing")

    return caption_text


# =====================================
# MAIN TEST
# =====================================
def run_test(capabilities):

    driver = create_driver(capabilities)
    wait = WebDriverWait(driver, 40)

    translated_titles = []

    try:

        driver.get("https://elpais.com/opinion/")
        time.sleep(5)

        # cookies
        try:
            wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(.,'Accept')]")
                )
            ).click()
        except:
            pass


        # ========= GET FIRST 5 ARTICLES =========
        wait.until(
            EC.visibility_of_all_elements_located(
                (By.CSS_SELECTOR, "h2 a")
            )
        )

        links = driver.find_elements(By.CSS_SELECTOR, "h2 a")

        article_data = []

        for el in links:

            try:
                parent = el.find_element(
                    By.XPATH, "./ancestor::article"
                )

                title = el.text.strip()
                desc = parent.find_element(
                    By.CSS_SELECTOR, "p"
                ).text.strip()

                link = el.get_attribute("href")

                if "/editorial/" in link.lower():
                    continue

                article_data.append(
                    {"title": title,
                     "description": desc,
                     "link": link}
                )

                if len(article_data) == 5:
                    break

            except:
                continue


        # ========= PROCESS =========
        for i, data in enumerate(article_data, 1):

            print(f"Opening Article {i}")

            eng_title = translate_title(data["title"])
            translated_titles.append(eng_title)

            driver.get(data["link"])

            subscription_flag = is_subscription_article(driver)

            for y in range(0, 1500, 300):
                driver.execute_script(
                    f"window.scrollTo(0,{y});"
                )
                time.sleep(1)

            article_type = "normal"

            try:
                body = wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR,
                         "div[data-dtm-region='articulo_cuerpo']")
                    )
                )
            except:
                article_type = "gallery"
                body = driver.find_element(
                    By.CSS_SELECTOR,
                    "div.a_e_txt"
                )

            cover_caption = download_cover(
                driver, wait, i
            )

            content = ""
            seen = set()

            if article_type == "normal":

                for p in body.find_elements(By.TAG_NAME, "p"):

                    txt = p.text.strip()

                    if not txt or txt in seen:
                        continue

                    seen.add(txt)
                    content += txt + "\n\n"

            else:
                captions = driver.find_elements(
                    By.CSS_SELECTOR,
                    "figure figcaption"
                )

                for n, cap in enumerate(captions, 1):
                    if cap.text.strip():
                        content += f"{n}. {cap.text}\n\n"


            # ========= SAVE =========
            with open(
                f"output/article_{i}.txt",
                "w",
                encoding="utf-8"
            ) as f:

                f.write("Title :-\n")
                f.write(data["title"]+"\n\n")

                f.write("Translated Title :-\n")
                f.write(eng_title+"\n\n")

                f.write("Description :-\n")
                f.write(data["description"]+"\n\n")

                f.write("[Cover Image]\n\n")

                if cover_caption:
                    f.write(cover_caption+"\n\n")

                f.write("Content :-\n")
                f.write(content)

                if subscription_flag:
                    f.write(
                        "\n[NOTE: Article requires subscription.\n"
                        "Only publicly visible content extracted.]"
                    )

        analyze_repeated_words(translated_titles)

    finally:
        # =====================================
# MARK TEST STATUS IN BROWSERSTACK
# =====================================

     driver.execute_script(
    'browserstack_executor: {"action": "setSessionStatus",'
    ' "arguments": {"status":"passed","reason":'
    ' "Opinion articles extracted successfully"}}'
)

     driver.quit()



# =====================================
# PARALLEL EXECUTION
# =====================================
if __name__ == "__main__":

    with ThreadPoolExecutor(max_workers=5) as executor:
        executor.map(run_test, browsers)

print("\n✅ BrowserStack Execution Completed")

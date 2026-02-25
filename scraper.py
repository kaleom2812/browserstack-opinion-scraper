from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
import os
import time
from deep_translator import GoogleTranslator
import re
from collections import Counter


# =====================================
# SETUP
# =====================================
os.makedirs("output", exist_ok=True)
os.makedirs("images", exist_ok=True)

options = Options()
options.add_argument("--lang=es-ES")
options.page_load_strategy = "eager"

prefs = {"intl.accept_languages": "es,es_ES"}
options.add_experimental_option("prefs", prefs)

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 40)

# =====================================
# OPEN OPINION PAGE
# =====================================
driver.get("https://elpais.com/opinion/")
time.sleep(5)

try:
    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(.,'Aceptar')]")
        )
    ).click()
except:
    pass


# =====================================
# SUBSCRIPTION DETECTION
# =====================================
def is_subscription_article():
    try:
        driver.find_element(
            By.XPATH,
            "//*[contains(text(),'Suscríbete') "
            "or contains(text(),'contenido exclusivo') "
            "or contains(text(),'Inicia sesión')]"
        )
        return True
    except:
        return False


# =====================================
# WAIT FOR OPINION TITLES TO LOAD
# =====================================
def wait_for_titles():

    wait.until(
        EC.visibility_of_all_elements_located(
            (By.CSS_SELECTOR, "h2 a")
        )
    )

    # ensure text actually rendered
    WebDriverWait(driver, 20).until(
        lambda d: all(
            el.text.strip() != ""
            for el in d.find_elements(By.CSS_SELECTOR, "h2 a")[:5]
        )
    )


# =====================================
# GET FIRST 5 ARTICLES
# =====================================
wait_for_titles()

headline_links = driver.find_elements(
    By.CSS_SELECTOR, "h2 a"
)


article_data = []

for link_el in headline_links:
    try:
        parent = link_el.find_element(
            By.XPATH, "./ancestor::article"
        )

        title = link_el.text.strip()
        description = parent.find_element(
            By.CSS_SELECTOR, "p"
        ).text.strip()

        link = link_el.get_attribute("href")

        if "/editorial/" in link.lower():
            continue

        article_data.append({
            "title": title,
            "description": description,
            "link": link
        })

        if len(article_data) == 5:
            break

    except:
        continue


# =====================================
# DOWNLOAD COVER IMAGE
# =====================================
def download_cover(article_no):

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
        print("Cover image not found")

    return caption_text


# =====================================
# TRANSLATE TITLE TO ENGLISH
# =====================================
def translate_title(spanish_title):

    try:
        translated = GoogleTranslator(
            source="es",
            target="en"
        ).translate(spanish_title)

        return translated

    except Exception as e:
        print("Translation failed:", e)
        return spanish_title
    
translated_titles = []


# =====================================
# PROCESS ARTICLES
# =====================================
for i, data in enumerate(article_data, start=1):

    print(f"\nOpening Article {i}")
    english_title = translate_title(data["title"])
    translated_titles.append(english_title)

    print("Translated Title:", english_title)

    driver.get(data["link"])

    subscription_flag = is_subscription_article()

    # lazy loading
    for y in range(0, 1500, 300):
        driver.execute_script(f"window.scrollTo(0,{y});")
        time.sleep(1)

    article_body = None

    # NORMAL ARTICLE
    try:
        article_body = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR,
                 "div[data-dtm-region='articulo_cuerpo']")
            )
        )
        article_type = "normal"

    except:
        article_type = "gallery"

    # PHOTO GALLERY
    if article_type == "gallery":
        try:
            article_body = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div.a_e_txt")
                )
            )
            print("Photo gallery detected")
        except:
            print("Article body not found")
            continue

    # COVER IMAGE
    cover_caption = download_cover(i)

    # =====================================
    # CONTENT EXTRACTION
    # =====================================
    content = ""
    seen = set()

    if article_type == "normal":

        paragraphs = article_body.find_elements(By.TAG_NAME, "p")

        for p in paragraphs:
            text = p.text.strip()

            if (
                not text or
                text in seen or
                text == data["title"] or
                text == data["description"]
            ):
                continue

            seen.add(text)
            content += text + "\n\n"

    else:
        captions = driver.find_elements(
            By.CSS_SELECTOR,
            "figure figcaption"
        )

        img_no = 1

        for cap in captions:
            text = cap.text.strip()

            if not text:
                continue

            content += f"{img_no}. {text}\n\n"
            img_no += 1


    # =====================================
    # SAVE OUTPUT
    # =====================================
    filepath = f"output/article_{i}.txt"

    with open(filepath, "w", encoding="utf-8") as f:

        f.write("Title :-\n")
        f.write(data["title"] + "\n\n")
        f.write("Translated Title (English) :-\n")
        f.write(english_title + "\n\n")

        f.write("Description :-\n")
        f.write(data["description"] + "\n\n")

        f.write("[Cover Image]\n\n")

        if cover_caption:
            f.write(cover_caption + "\n\n")

        f.write("Content :-\n")
        f.write(content)

        # ✅ SUBSCRIPTION NOTE
        if subscription_flag:
            f.write(
                "\n[NOTE: Few articles requires subscription.\n"
                "Only publicly visible content has been extracted.]\n"
            )
            
# =====================================
# STEP 4 - WORD FREQUENCY ANALYSIS
# =====================================
def analyze_repeated_words(titles):

    all_words = []

    for title in titles:

        # lowercase
        title = title.lower()

        # remove punctuation
        title = re.sub(r"[^\w\s]", "", title)

        words = title.split()

        all_words.extend(words)

    word_count = Counter(all_words)

    repeated_words = {
        word: count
        for word, count in word_count.items()
        if count > 2
    }

    print("\n========== REPEATED WORDS ==========")

    if repeated_words:
        for word, count in repeated_words.items():
            print(f"{word} → {count} times")
    else:
        print("No words repeated more than twice.")


        


print("\n✅ ALL 5 OPINION ARTICLES EXTRACTED SUCCESSFULLY")

analyze_repeated_words(translated_titles)
driver.quit()

# BrowserStack Opinion Article Scraper

## Overview
This project automates extraction of opinion articles from EL PAÍS using Selenium and executes the scraper across multiple browsers and real devices using BrowserStack Automate.

---

## Features
- Extracts first 5 Opinion articles
- Captures:
  - Title
  - Description
  - Cover Image
  - Article Content
- Handles subscription-based articles
- Supports photo gallery articles
- Spanish → English title translation
- Word frequency analysis
- Parallel cross-browser execution

---

## BrowserStack Execution
The scraper runs on:

- Chrome (Windows)
- Edge (Windows)
- Firefox (Windows)
- iPhone 14 (iOS)
- Samsung Galaxy S22 (Android)

---

## Public BrowserStack Build
🔗 **Execution Link:**  
https://automate.browserstack.com/projects/Default+Project/builds/Opinion+Build/5?tab=tests&testListView=flat&public_token=f5243136450ff1f55527953b13cc81cb1aae5bb977be7f210b5bbca79de5c59f

Session recordings and logs are available via the above link.

---

## Installation

```bash
pip install -r requirements.txt

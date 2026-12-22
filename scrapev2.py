import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import urllib3
import re
import time
from email.utils import parsedate_to_datetime
from deep_translator import GoogleTranslator
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
from urllib.parse import urljoin, quote


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}

# ---- Scraper Functions ----



def scrape_mateenbar_and_pultron():
    all_articles = []
    errors = []
    scrape_mateenbar_and_pultron.last_subsite_results = {}

    # --- Pultron News ---
    try:
        url_pultron = "https://pultron.com/insights/pultron-composite-news/"
        response_pultron = requests.get(url_pultron, headers=HEADERS, verify=False, timeout=30)
        response_pultron.raise_for_status()
        soup_pultron = BeautifulSoup(response_pultron.content, 'html.parser')

        articles_pultron = soup_pultron.select('div.blog-type-blog')
        scrape_mateenbar_and_pultron.last_subsite_results["Pultron"] = "ok"
        for article in articles_pultron:
            h2_tag = article.find('h2')
            a_tag = h2_tag.find_parent('a') if h2_tag else None
            title = h2_tag.get_text(strip=True) if h2_tag else ""
            link = a_tag['href'] if a_tag and a_tag.has_attr('href') else ""
            if link.startswith('/'):
                link = f"https://pultron.com{link}"

            img_tag = article.find('img', class_='img-fluid')
            img_url = img_tag['src'] if img_tag else ""
            if img_url.startswith('/'):
                img_url = f"https://pultron.com{img_url}"

            # Date parsing
            date_text = ""
            article_date = None
            date_tag = article.find('div', class_='blog-post-meta')
            if date_tag:
                date_text = date_tag.get_text(strip=True)
                for fmt in ["%d %B %Y", "%B %d, %Y", "%d %b %Y"]:
                    try:
                        article_date = datetime.strptime(date_text, fmt)
                        break
                    except ValueError:
                        continue

            summary_tag = article.find('div', class_='post-summary')
            summary = summary_tag.get_text(strip=True) if summary_tag else ""

            all_articles.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date.strftime("%B %d, %Y") if article_date else date_text,
                "Link": link,
                "Image": img_url,
                "Summary": summary,
                "Source": "Mateenbar Pultron"
            })
    except Exception as e:
        errors.append(f"Pultron: {e}")
        scrape_mateenbar_and_pultron.last_subsite_results["Pultron"] = f"error: {e}"

    # --- Mateenbar Blog ---
    try:
        url_mateenbar = "https://mateenbar.com/en-us/blog/"
        response_mateenbar = requests.get(url_mateenbar, headers=HEADERS, verify=False, timeout=30)
        response_mateenbar.raise_for_status()
        soup_mateenbar = BeautifulSoup(response_mateenbar.content, "html.parser")

        article_blocks = soup_mateenbar.find_all("article")
        scrape_mateenbar_and_pultron.last_subsite_results["Mateenbar"] = "ok"
        for block in article_blocks:
            title_tag = block.find("a", itemprop="url")
            title = title_tag.get("title", "").strip() if title_tag else ""
            link = title_tag.get("href", "") if title_tag else ""
            if link and not link.startswith("http"):
                link = "https://mateenbar.com" + link

            # Extract date from URL
            date_text = ""
            article_date = None
            if link:
                parts = link.split("/")
                if len(parts) >= 7:
                    year, month, day = parts[4], parts[5], parts[6]
                    date_text = f"{year}-{month}-{day}"
                    try:
                        article_date = datetime.strptime(date_text, "%Y-%m-%d")
                    except ValueError:
                        article_date = None

            img_tag = block.find("img", class_="wp-post-image")
            image_url = img_tag["src"] if img_tag and img_tag.has_attr("src") else ""
            summary_tag = block.find("div", class_="mkd-post-text-inner")
            summary_text = summary_tag.get_text(strip=True) if summary_tag else ""

            all_articles.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date.strftime("%B %d, %Y") if article_date else date_text,
                "Link": link,
                "Image": image_url,
                "Summary": summary_text,
                "Source": "Mateenbar Pultron"
            })
    except Exception as e:
        errors.append(f"Mateenbar: {e}")
        scrape_mateenbar_and_pultron.last_subsite_results["Mateenbar"] = f"error: {e}"

    res = scrape_mateenbar_and_pultron.last_subsite_results
    for sub, dom in (("Pultron", "pultron.com"), ("Mateenbar", "mateenbar.com")):
        if res.get(sub) == "ok":
            res[sub + "_count"] = sum(1 for a in all_articles if dom in (a.get("Link") or ""))

    if not all_articles and errors:
        raise RuntimeError("; ".join(errors))
    return all_articles


def scrape_ancon():
    url = "https://www.ancon.co.uk/whats-new"
    base_url = "https://www.ancon.co.uk"
    articles_data = []

    # Use your existing HEADERS
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, 'html.parser')
    articles = soup.find_all('article', class_='post')

    for article in articles:
        # Title and link
        title_tag = article.find('h2', class_='post__title')
        link_tag = title_tag.find('a') if title_tag else None
        title = link_tag.text.strip() if link_tag else ""
        link = link_tag['href'] if link_tag else ""
        if link.startswith("/"):
            link = base_url + link

        # Date
        time_tag = article.find('time')
        if time_tag and time_tag.has_attr('datetime'):
            datetime_str = time_tag['datetime']
            try:
                article_date = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
            except Exception:
                article_date = None
        else:
            datetime_str = ""
            article_date = None

        # Image
        img_tag = article.find('img')
        image_url = ""
        if img_tag:
            # Prefer lazy-loaded image
            if img_tag.has_attr('data-srcset'):
                image_url = img_tag['data-srcset'].split()[0]
            elif img_tag.has_attr('src'):
                image_url = img_tag['src']
            if image_url.startswith("/"):
                image_url = base_url + image_url
            # Ignore placeholder images
            if "placeholder" in image_url.lower():
                image_url = ""

        # Assemble article data
        articles_data.append({
            "Title": title,
            "DateText": datetime_str,
            "Date": article_date,
            "Link": link,
            "Image": image_url,
            "Summary": "",
            "Source": "Ancon"
        })

    return articles_data


def scrape_nvent_lenton():
    url = "https://www.nvent.com/en-sg/insights"
    base_url = "https://www.nvent.com"
    articles_data = []
    seen = set()

    response = requests.get(url, headers=HEADERS, verify=False, timeout=30)
    if response.status_code == 403 or "Just a moment" in (response.text or "")[:2000]:
        raise RuntimeError(f"Cloudflare/403 blocked {response.url}")
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')

    for a in soup.select("a[href*='/insights/']"):
        href = (a.get("href") or "").strip()
        if not href or "insights-listing" in href or not re.search(r"/insights/[^/?#]+", href):
            continue
        link = urljoin(base_url, href)
        if link in seen:
            continue

        date_el = a.select_one(".blog-hero__date, .blog-feature__date, .blog-insight__date")
        title_el = a.select_one("h2, h3, h4, .blog-hero__title, .blog-insight__title, .blog-feature__secondary--title")
        img_tag = a.select_one("img")
        desc_el = a.select_one(".blog-hero__description, .blog-feature__description")

        if not date_el or not title_el:
            card = a.find_parent(class_=re.compile(
                r"blog-hero__main|blog-feature__story|blog-feature__lead|blog-insight__latest-content"
            ))
            if card:
                date_el = date_el or card.select_one(".blog-hero__date, .blog-feature__date, .blog-insight__date")
                title_el = title_el or card.select_one("h2, h3, h4, .blog-hero__title, .blog-insight__title")
                img_tag = img_tag or card.select_one("img")
                desc_el = desc_el or card.select_one(".blog-hero__description")

        title = (title_el.get_text(strip=True) if title_el else "").strip()
        if not title or title.lower() in {"explore topics", "insights", "read article", "view all topics"}:
            continue

        date_text = date_el.get_text(strip=True) if date_el else ""
        article_date = None
        if date_text:
            for fmt in ("%b %d, %Y", "%B %d, %Y", "%d %B %Y", "%d %b %Y"):
                try:
                    article_date = datetime.strptime(date_text, fmt)
                    break
                except Exception:
                    continue

        image_url = ""
        if img_tag:
            if img_tag.has_attr("data-src"):
                image_url = img_tag["data-src"]
            elif img_tag.has_attr("srcset"):
                image_url = img_tag["srcset"].split(",")[0].strip().split()[0]
            elif img_tag.has_attr("src"):
                image_url = img_tag["src"]
            if image_url.startswith("/"):
                image_url = base_url + image_url
            if "placeholder" in image_url.lower():
                image_url = ""

        summary = desc_el.get_text(strip=True) if desc_el else ""

        seen.add(link)
        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": image_url,
            "Summary": summary,
            "Source": "nVent LENTON"
        })

    return articles_data

def scrape_moment_latest_news():
    import re
    from urllib.parse import urljoin
    from datetime import datetime

    url = "https://www.moment-solutions.com/latest-news/"
    base_url = "https://www.moment-solutions.com"
    articles_data = []

    resp = requests.get(url, headers=HEADERS, verify=False, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    # Heuristic: the listing uses "Read more" links; use those as anchors for each card
    read_more_links = soup.find_all(
        "a",
        string=lambda s: isinstance(s, str) and "read more" in s.lower()
    )

    DATE_PAT = re.compile(r"([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})")

    for a in read_more_links:
        # Link
        href = (a.get("href") or "").strip()
        link = urljoin(base_url, href) if href else ""

        # Find a reasonable container that holds title/date/img
        container = a
        for _ in range(6):
            if not container or not getattr(container, "parent", None):
                break
            container = container.parent
            if container.find(["h2", "h3", "h4"]):
                break

        # Title
        title = ""
        for tag in ["h2", "h3", "h4"]:
            t = container.find(tag) if container else None
            if t and t.get_text(strip=True):
                title = t.get_text(strip=True)
                break
        if not title:
            t = a.find_previous(["h2", "h3", "h4"])
            if t:
                title = t.get_text(strip=True)

        # Date
        date_text = ""
        article_date = None
        block_text = container.get_text(" ", strip=True) if container else ""
        m = DATE_PAT.search(block_text)
        if m:
            date_text = m.group(1)
            for fmt in ("%B %d, %Y", "%b %d, %Y"):
                try:
                    article_date = datetime.strptime(date_text, fmt)
                    break
                except Exception:
                    pass

        # Image
        image_url = ""
        img = (container.find("img") if container else None) or a.find_previous("img")
        if img:
            candidate = ""
            if img.has_attr("srcset"):
                # Take first candidate in srcset
                first_part = img["srcset"].split(",")[0].strip().split()
                if first_part:
                    candidate = first_part[0]
            elif img.has_attr("src"):
                candidate = img["src"]
            if candidate.startswith("/"):
                candidate = urljoin(base_url, candidate)
            if "placeholder" in candidate.lower():
                candidate = ""
            image_url = candidate

        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": image_url,
            "Summary": "",
            "Source": "Moment (Leviat)"
        })

    # De-dup by Link (the page can sometimes repeat blocks)
    seen, deduped = set(), []
    for item in articles_data:
        if item["Link"] and item["Link"] not in seen:
            deduped.append(item)
            seen.add(item["Link"])

    return deduped

def linxion_scrape():
    url = "https://www.linxion.com/blog/"
    articles_data = []
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')

    articles = soup.find_all('article', class_='entry-card')

    for article in articles:
        # Title and link
        title_tag = article.find('h2', class_='entry-title')
        link_tag = title_tag.find('a') if title_tag else None
        title = link_tag.get_text(strip=True) if link_tag else ""
        link = link_tag['href'] if link_tag and link_tag.has_attr('href') else ""
        if link and not link.startswith("http"):
            link = "https://www.linxion.com" + link

        # Image
        img_tag = article.find('img')
        image_url = img_tag['src'] if img_tag and img_tag.has_attr('src') else ""

        # Extract date from image URL footprint
        date_text = ""
        article_date = None
        if image_url:
            match = re.search(r"/uploads/(\d{4})/(\d{2})/", image_url)
            if match:
                year, month = match.groups()
                date_text = f"{month}.{year}"
                try:
                    article_date = datetime.strptime(f"{year}-{month}-01", "%Y-%m-%d")
                except Exception:
                    article_date = None

        # Category
        category_tag = article.find('ul', class_='entry-meta')
        category = ""
        if category_tag:
            cat_link = category_tag.find('a')
            category = cat_link.get_text(strip=True) if cat_link else ""

        # Excerpt
        excerpt_tag = article.find('div', class_='entry-excerpt')
        summary = excerpt_tag.get_text(strip=True) if excerpt_tag else ""

        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": image_url,
            "Summary": summary,
            "Source": "Linxion",
        })

    return articles_data

def scrape_macalloy():
    from urllib.parse import urljoin
    import time
    from datetime import datetime

    url = "https://macalloy.com/news/"
    base = "https://macalloy.com"
    articles_data = []

    resp = requests.get(url, headers=HEADERS, verify=False, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    # same selector you used
    title_tags = soup.find_all("h2", class_="post__title entry-title h4")

    def first_image(article_soup, page_link):
        # 1) typical featured image
        img = (article_soup.select_one("div.post__thumbnail img")
               or article_soup.select_one(".entry-content img")
               or article_soup.select_one("article img")
               or article_soup.find("img"))
        cand = ""
        if img:
            if img.has_attr("srcset"):
                # take first candidate in srcset
                part = img["srcset"].split(",")[0].strip().split()
                if part:
                    cand = part[0]
            if not cand:
                cand = (img.get("src") or "").strip()
        # 2) fall back to OG/Twitter image
        if not cand:
            meta = (article_soup.find("meta", attrs={"property": "og:image"})
                    or article_soup.find("meta", attrs={"name": "twitter:image"}))
            if meta and meta.get("content"):
                cand = meta["content"].strip()
        # absolutize
        return urljoin(page_link, cand) if cand else ""

    for title_tag in title_tags:
        link_tag = title_tag.find("a")
        title = link_tag.get_text(strip=True) if link_tag else (title_tag.get_text(strip=True) if title_tag else "")
        link = link_tag["href"].strip() if link_tag and link_tag.has_attr("href") else ""
        link = urljoin(base, link)

        date_text = ""
        article_date = None
        image_url = ""

        if link:
            try:
                article_resp = requests.get(link, headers=HEADERS, verify=False, timeout=30)
                article_resp.raise_for_status()
                article_soup = BeautifulSoup(article_resp.content, "html.parser")

                # date (prefer datetime attr)
                time_tag = article_soup.find("time")
                if time_tag:
                    date_text = (time_tag.get("datetime") or time_tag.get_text(strip=True)).strip()
                # parse a few common forms
                try:
                    article_date = datetime.fromisoformat(date_text.replace("Z", "+00:00"))
                except Exception:
                    try:
                        article_date = datetime.strptime(date_text[:10], "%Y-%m-%d")
                    except Exception:
                        article_date = None

                # first image inside the article page
                image_url = first_image(article_soup, link)

            except Exception:
                pass
            time.sleep(0.2)

        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": image_url,
            "Summary": "",
            "Source": "Macalloy"
        })

    return articles_data




def scrape_terwa():
    url = "https://www.terwa.com/en/news.html"
    articles_data = []
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')
    articles = soup.find_all('div', class_='news-article-body')
    for article in articles:
        date_tag = article.find('span', class_='time')
        date_text = date_tag.get_text(strip=True) if date_tag else ""
        try:
            article_date = datetime.strptime(date_text, "%d-%m-%Y")
        except Exception:
            article_date = None
        h2_tag = article.find('h2', class_='news-article-title')
        a_tag = h2_tag.find('a') if h2_tag else None
        title = a_tag.get_text(strip=True) if a_tag else ""
        link = a_tag['href'] if a_tag and a_tag.has_attr('href') else ""
        if link and not link.startswith("http"):
            link = "https://www.terwa.com" + link
        figure_tag = article.find_previous_sibling('figure')
        img_url = ""
        if figure_tag and 'style' in figure_tag.attrs:
            style = figure_tag['style']
            start = style.find("url('") + 5
            end = style.find("')", start)
            img_url = style[start:end] if start > 4 and end > start else ""
            if img_url and not img_url.startswith("http"):
                img_url = "https://www.terwa.com" + img_url
        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": img_url,
            "Summary": "",
            "Source": "Terwa"
        })
    return articles_data


    url = "https://srgglobal.com.au/news-media/"
    articles_data = []
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')
    articles = soup.find_all('div', class_='post')
    for article in articles:
        a_tag = article.find('a')
        link = a_tag['href'] if a_tag and a_tag.has_attr('href') else ""
        h3_tag = article.find('h3')
        title = h3_tag.get_text(strip=True) if h3_tag else ""
        date_span = article.find('span', class_='post-date')
        date_text = date_span.get_text(strip=True) if date_span else ""
        try:
            article_date = datetime.strptime(date_text, "%b %d, %Y")
        except Exception:
            article_date = None
        img_url = ""
        img_div = article.find('div', class_='post-img')
        if img_div and 'style' in img_div.attrs:
            style = img_div['style']
            start = style.find("url('") + 5
            end = style.find("')", start)
            img_url = style[start:end] if start > 4 and end > start else ""
            if img_url and not img_url.startswith("http"):
                img_url = "https://srgglobal.com.au" + img_url
        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": img_url,
            "Summary": "",
            "Source": "SRG Global"
        })
    return articles_data

def scrape_anker_schroeder():
    url = "https://www.anker.de/en/news"
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "html.parser")
    articles = []
    for li in soup.select('ul.row > li.col-md-12'):
        title_tag = li.find('h3')
        title = title_tag.get_text(strip=True) if title_tag else ''
        link_tag = title_tag.find_parent('a') if title_tag else None
        link = link_tag['href'] if link_tag and link_tag.has_attr('href') else ''
        if link and not link.startswith("http"):
            link = "https://www.anker.de" + link
        img_tag = li.find('img')
        img_src = img_tag['data-src'] if img_tag and img_tag.has_attr('data-src') else ''
        if img_src and not img_src.startswith("http"):
            img_src = "https://www.anker.de" + img_src
        text_container = li.find('div', class_='col-md-10')
        summary = ''
        if text_container:
            p_tags = text_container.find_all('p')
            summary = "\n".join([p.get_text(strip=True) for p in p_tags]) if p_tags else ''
        articles.append({
            "Title": title,
            "DateText": "",
            "Date": None,
            "Link": link,
            "Image": img_src,
            "Summary": summary,
            "Source": "Anker Schroeder"
        })
    return articles
def _parse_date_safe(text: str, datetime_attr: str = None):
    """
    Parse date robustly. Prefer `datetime_attr` if provided (YYYY-MM-DD).
    Fallback to trying multiple common formats.
    Returns (date_obj, iso_text) or (None, None) if parsing fails.
    """
    if datetime_attr:
        try:
            d = datetime.strptime(datetime_attr.strip(), "%Y-%m-%d").date()
            return d, d.isoformat()
        except Exception:
            pass

    candidates = [
        "%m/%d/%Y",  # 11/28/2025
        "%d/%m/%Y",  # 28/11/2025
        "%m-%d-%Y",
        "%d-%m-%Y",
        "%b %d, %Y", # Nov 28, 2025
        "%B %d, %Y", # November 28, 2025
        "%Y-%m-%d",
    ]
    for fmt in candidates:
        try:
            d = datetime.strptime(text.strip(), fmt).date()
            return d, d.isoformat()
        except Exception:
            continue
    return None, None

def scrape_dywidag_selenium():
    options = Options()
    options.add_argument("--headless=new")  # Chrome 109+; for older Chrome use "--headless"
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=options)
    driver.get("https://dywidag.com/press")

    wait = WebDriverWait(driver, 20)
    # Wait for at least one press card to be present
    # Use a flexible CSS selector: any div containing `press-card` in its class list
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[class*='press-card']")))

    # Try to load more items—scrolling to bottom a few times to trigger lazy load
    # (If there is a "Load more" button, click it instead.)
    last_height = driver.execute_script("return document.body.scrollHeight")
    for _ in range(5):  # adjust iterations if you want to load more
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

    soup = BeautifulSoup(driver.page_source, "html.parser")
    # Find cards more broadly
    cards = soup.select("div[class*='press-card'], article[class*='press-card']")
    articles_data = []

    for card in cards:
        # Title: look for h2/h3, or anchor with card title
        title_tag = card.find(["h2", "h3"])
        if not title_tag:
            # sometimes the title is within an <a>
            title_tag = card.find("a")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Link: prefer the first anchor inside the card
        a_tag = card.find("a", href=True)
        link = a_tag["href"].strip() if a_tag else ""
        if link and not link.startswith("http"):
            link = "https://dywidag.com" + link

        # Summary: try paragraph inside the card
        summary_tag = card.find("p")
        summary = summary_tag.get_text(strip=True) if summary_tag else ""

        # Date: prefer <time> element (often has datetime="YYYY-MM-DD")
        date_text = ""
        date_iso_attr = None
        time_tag = card.find("time")
        if time_tag:
            date_text = time_tag.get_text(strip=True)
            date_iso_attr = time_tag.get("datetime")

        if not date_text:
            # fallback: a span likely containing the date
            # Try spans that look like a date (contains '/' or month name)
            span_candidates = card.find_all("span")
            for s in span_candidates:
                txt = s.get_text(strip=True)
                if any(ch in txt for ch in ["/", "-", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul",
                                            "Aug", "Sep", "Oct", "Nov", "Dec"]):
                    date_text = txt
                    break

        date_obj, date_iso = _parse_date_safe(date_text, datetime_attr=date_iso_attr)

        # Static image
        img_url = "https://raw.githubusercontent.com/jumpbcc158/Logos/main/DYWIDAG_16x9.png"

        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": date_obj.isoformat() if date_obj else None,
            "Link": link,
            "Image": img_url,
            "Summary": summary,
            "Source": "Dywidag"
        })

    driver.quit()
    return articles_data


from datetime import datetime
BASE_URL = "https://www.annahuette.com"
LISTING_URL = urljoin(BASE_URL, "/news/")
TRANSLATE_PREFIX = "https://translate.google.com/translate?hl=en&sl=de&u="

GERMAN_MONTHS = {
    'Januar': 'January', 'Februar': 'February', 'März': 'March',
    'April': 'April', 'Mai': 'May', 'Juni': 'June', 'Juli': 'July',
    'August': 'August', 'September': 'September', 'Oktober': 'October',
    'November': 'November', 'Dezember': 'December'
}

def _build_driver(headless=True):
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
    return webdriver.Chrome(options=opts)

def _map_german_months(s: str) -> str:
    for de, en in GERMAN_MONTHS.items():
        s = s.replace(de, en)
    return s

def _parse_date_from_strings(candidates):
    """
    Try ISO (from datetime attribute), dd.mm.yyyy, or German month text -> English.
    Return 'YYYY-MM-DD' or '' if none matched.
    """
    for raw in candidates:
        if not raw:
            continue
        text = raw.strip()

        # 1) ISO 'yyyy-mm-dd' in attributes or strings
        m = re.search(r"(\d{4}-\d{2}-\d{2})", text)
        if m:
            try:
                dt = datetime.strptime(m.group(1), "%Y-%m-%d")
                return dt.strftime("%Y-%m-%d")
            except Exception:
                pass

        # 2) dd.mm.yyyy or d.m.yyyy
        m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", text)
        if m:
            try:
                d, mn, y = map(int, m.groups())
                dt = datetime(y, mn, d)
                return dt.strftime("%Y-%m-%d")
            except Exception:
                pass

        # 3) German month words -> English, then parse common formats
        t = _map_german_months(text)
        t = re.sub(r'(\d{1,2})\.', r'\1', t)  # "3. Juli 2025" -> "3 Juli 2025"
        for fmt in ("%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%d %b %Y", "%B %d %Y"):
            try:
                dt = datetime.strptime(t, fmt)
                return dt.strftime("%Y-%m-%d")
            except Exception:
                continue

    return ""

def _accept_cookies_if_present(driver, wait):
    try:
        cookie_btn = wait.until(EC.presence_of_element_located((
            By.XPATH, "//button[contains(., 'Accept') or contains(., 'Zustimmen') or contains(., 'OK')]"
        )))
        cookie_btn.click()
        time.sleep(0.3)
    except Exception:
        pass

def _scroll_to_bottom(driver):
    # Basic lazy-load support: scroll in steps
    last_h = 0
    for _ in range(10):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(0.3)
        h = driver.execute_script("return document.body.scrollHeight")
        if h == last_h:
            break
        last_h = h

def _collect_listing_items_on_page(driver, wait):
    """
    Collect all article items on the current listing page as plain strings.
    Returns a list of dicts: {title, url, img, summary}
    """
    _scroll_to_bottom(driver)  # ensure lazy images/text rendered

    # Grab all <h2><a>
    link_elems = driver.find_elements(By.CSS_SELECTOR, "h2 a[href]")
    items = []

    for a in link_elems:
        try:
            title = (a.get_attribute("innerText") or a.text or "").strip()
            href = a.get_attribute("href") or ""
            url = href if href.startswith("http") else urljoin(BASE_URL, href)

            # Nearest preceding img in DOM order
            img_url = ""
            try:
                img_elem = a.find_element(By.XPATH, "ancestor-or-self::*[1]/preceding::img[1]")
                img_url = img_elem.get_attribute("src") or img_elem.get_attribute("data-src") or ""
            except Exception:
                pass

            # Nearest following paragraph as summary
            summary = ""
            try:
                p_elem = a.find_element(By.XPATH, "ancestor-or-self::*[1]/following::p[1]")
                summary = (p_elem.get_attribute("innerText") or p_elem.text or "").strip()
            except Exception:
                pass

            items.append({
                "title": title,
                "url": url,
                "img": img_url,
                "summary": summary
            })
        except Exception:
            continue

    return items

def _find_next_page_and_go(driver):
    """
    Try common 'next' links. Returns True if navigated; False otherwise.
    """
    candidates = [
        "//a[contains(@class,'next')]",
        "//a[contains(., 'Older') or contains(., 'Ältere') or contains(., 'Weiter') or contains(., 'Nächste')]",
        "//a[@rel='next']"
    ]
    for xp in candidates:
        links = driver.find_elements(By.XPATH, xp)
        for l in links:
            try:
                href = l.get_attribute("href") or ""
                if href:
                    l.click()
                    time.sleep(0.8)
                    return True
            except Exception:
                # As a fallback, navigate via href directly
                try:
                    if href:
                        driver.get(href)
                        time.sleep(0.8)
                        return True
                except Exception:
                    continue
    return False

def scrape_annahutte_selenium_all(headless=True, timeout=20, date_fmt="%Y-%m-%d"):
    # Listing and article dates via requests; Elementor includes dates in static HTML.
    nav_slugs = (
        "ueberuns",
        "zertifizierungen-managementsysteme",
        "referenzprojekte",
        "downloadbereich",
    )
    articles = []
    resp = requests.get(LISTING_URL, headers=HEADERS, verify=False, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    seen = set()
    items = []
    for a in soup.select("h2 a[href]"):
        title = a.get_text(strip=True)
        href = a.get("href") or ""
        url = href if href.startswith("http") else urljoin(BASE_URL, href)
        path = url.rstrip("/").lower()
        if not title or url in seen or any(slug in path for slug in nav_slugs):
            continue
        seen.add(url)
        img = a.find_previous("img")
        img_url = ""
        if img:
            img_url = img.get("src") or img.get("data-src") or ""
        p = a.find_next("p")
        summary = p.get_text(strip=True) if p else ""
        items.append({
            "title": title,
            "url": url,
            "img": img_url,
            "summary": summary
        })

    for it in items:
        url = it["url"]
        translated_link = TRANSLATE_PREFIX + quote(url, safe="")
        article_date = ""
        date_text = ""
        try:
            art = requests.get(url, headers=HEADERS, verify=False, timeout=timeout)
            art.raise_for_status()
            asoup = BeautifulSoup(art.content, "html.parser")
            date_candidates = []
            for te in asoup.find_all("time"):
                date_candidates.append(te.get("datetime"))
                date_candidates.append(te.get_text(" ", strip=True))
            for sel in (
                "meta[property='article:published_time']",
                "meta[name='date']",
                "meta[name='pubdate']",
                "meta[name='DC.date']",
                "meta[itemprop='datePublished']",
            ):
                for me in asoup.select(sel):
                    date_candidates.append(me.get("content"))
            date_el = asoup.select_one(".elementor-post-info__item--type-date")
            if date_el:
                date_text = date_el.get_text(" ", strip=True)
                date_candidates.append(date_text)
            article_date_iso = _parse_date_from_strings(date_candidates)
            if article_date_iso:
                dt = datetime.strptime(article_date_iso, "%Y-%m-%d")
                article_date = dt.strftime(date_fmt)
            if not date_text:
                date_text = article_date
        except Exception:
            pass

        articles.append({
            "Title": it["title"],
            "Date": article_date,
            "DateText": date_text or article_date,
            "Summary": it["summary"],
            "Image": it["img"],
            "Link": translated_link,
            "Source": "SAH Annahutte"
        })

    return articles


def scrape_peikko():
    base_url = "https://www.peikko.com"
    categories = {
        "Company News": "/news-and-events/company-news/",
        "Product News": "/news-and-events/product-news/",
        "Stories": "/news-and-events/stories/",
        "Events": "/news-and-events/events/"
    }

    articles_data = []

    for category_name, path in categories.items():
        url = base_url + path
        response = requests.get(url, headers=HEADERS, verify=False)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        if category_name == "Events":
            articles = soup.find_all('div', class_='content-wrapper')
        else:
            articles = soup.find_all('div', class_='post')

        for article in articles:
            # Title and link
            title_tag = article.find('h2')
            link_tag = article.find('a') if title_tag else None
            title = title_tag.get_text(strip=True) if title_tag else ""
            link = link_tag['href'] if link_tag and link_tag.has_attr('href') else ""
            if link.startswith("/"):
                link = base_url + link

            # Date handling
            date_tag = article.find('span', class_='date')
            datetime_str = date_tag.get_text(strip=True) if date_tag else ""
            article_date = None

            if category_name == "Events":
                # Handle date range
                if "-" in datetime_str:
                    start_str, end_str = [d.strip() for d in datetime_str.split("-")]
                    try:
                        start_date = datetime.strptime(start_str, "%d.%m.%Y")
                        end_date = datetime.strptime(end_str, "%d.%m.%Y")
                        article_date = start_date
                        title = f"{title} ({start_str} - {end_str})"
                        datetime_str = start_str
                    except Exception:
                        article_date = None
                else:
                    try:
                        article_date = datetime.strptime(datetime_str, "%d.%m.%Y")
                    except Exception:
                        article_date = None

                # Image from <img>
                img_tag = article.find('img')
                image_url = img_tag['src'] if img_tag and img_tag.has_attr('src') else ""
            else:
                # Non-event image from style
                image_div = article.find('div', class_='image')
                image_url = ""
                if image_div and image_div.has_attr('style'):
                    style = image_div['style']
                    if "url(" in style:
                        image_url = style.split("url(")[1].split(")")[0]

            # Assemble article data
            articles_data.append({
                "Title": title,
                "DateText": datetime_str,
                "Date": article_date,
                "Link": link,
                "Image": image_url,
                "Summary": "",
                "Source": "Peikko",
                "Category": category_name
            })

    return articles_data


def scrape_splice_sleeve():
    # No English news page available
    return [{
        "Title": "",
        "DateText": "",
        "Date": None,
        "Link": "https://www.splicesleeve.com/",
        "Image": "",
        "Summary": "No news page available",
        "Source": "Splice Sleeve"
    }]


def scrape_williams_form():
    url = "https://www.williamsform.com/insights/"
    articles_data = []
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')
    articles = soup.find_all('h2', class_='post-title')
    for h2 in articles:
        a_tag = h2.find('a')
        title = a_tag.get_text(strip=True) if a_tag else ""
        link = a_tag['href'] if a_tag else ""
        article_tag = h2.find_parent('article')
        img_tag = article_tag.find('img') if article_tag else None
        img_url = img_tag['src'] if img_tag and img_tag.has_attr('src') else ""
        date_text = ""
        article_date = None
        match = re.search(r'/(\d{4})/(\d{2})/', img_url)
        if match:
            date_text = f"{match.group(1)}-{match.group(2)}"
            try:
                article_date = datetime.strptime(date_text, "%Y-%m")
            except Exception:
                article_date = None
        articles_data.append({
            "Title": title,
            "DateText": date_text,
            "Date": article_date,
            "Link": link,
            "Image": img_url,
            "Summary": "",
            "Source": "Williams Form"
        })
    return articles_data
# ---- Configurable Source List ----


def scrape_minova_apac_news():
    import re
    import requests
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    from datetime import datetime

    base_url = "https://www.minovaglobal.com"
    # /apac/news now 301-redirects to the global WordPress (Divi) listing at /news/
    url = f"{base_url}/news/"
    headers = globals().get("HEADERS", {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })

    r = requests.get(url, headers=headers, timeout=30, verify=False)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    out = []
    seen = set()
    for art in soup.select("article.et_pb_post"):
        try:
            a = art.select_one("h2.entry-title a") or art.select_one("a.entry-featured-image-url")
            if not a or not a.get("href"):
                continue
            link = urljoin(base_url, a["href"].strip())
            if link in seen:
                continue
            seen.add(link)
            title = a.get_text(" ", strip=True)

            pub = art.select_one(".post-meta .published")
            dt = datetime.strptime(pub.get_text(strip=True), "%b %d, %Y") if pub else None
            date_text = dt.strftime("%B %d, %Y") if dt else ""

            img = art.find("img")
            # src is a lazy-load SVG placeholder; real image is in data-src
            image_url = urljoin(base_url, (img.get("data-src") or "").strip()) if img and img.get("data-src") else ""

            p = art.select_one(".post-content p")
            summary = p.get_text(" ", strip=True) if p else ""
            if summary and len(summary) > 280:
                summary = summary[:277] + "…"

            out.append({
                "Title": title,
                "DateText": date_text,
                "Date": dt,
                "Link": link,
                "Image": image_url,
                "Summary": summary,
                "Source": "FiReP Minova"
            })
        except Exception:
            continue

    return out

def scrape_tagembed_widget_headless(
    widget_url: str = "https://widget.tagembed.com/298372?website=1",
    max_posts: int = 200,
    max_clicks: int = 10,
    headless: bool = True,
):
    """
    Scrape a Tagembed widget *without* API key by rendering in a real browser and
    capturing the JSON responses that the widget loads from api.tagembed.com.

    Returns list of dicts with keys:
      Title, DateText, Date (datetime|None), Link, Image, Summary, Source
    """
    import re
    from datetime import datetime
    from urllib.parse import urlparse
    from collections import deque

    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        raise RuntimeError(
            "Playwright is required. Install with:\n"
            "  pip install playwright\n"
            "  playwright install"
        ) from e

    def map_feeds(feeds):
        out = []
        for f in feeds:
            if isinstance(f.get("content"), dict):  # newer Tagembed API schema (body.Posts)
                c, au, md = f["content"], f.get("author") or {}, f.get("media") or {}
                f = {
                    "postContent": c.get("text") or c.get("title") or "",
                    "postAuthorName": au.get("name") or au.get("username") or c.get("feedName") or "",
                    "postMediaFile": (md.get("image") or {}).get("large") or "",
                    "postUrl": f.get("link") or "",
                    "postCreatedAt": f.get("createdAt"),
                }
            content = (f.get("postContent") or "").strip()
            author  = f.get("postAuthorName") or f.get("postUsername") or f.get("feedName") or ""
            network = f.get("networkName") or ""
            # Title strategy: Author — first part of content (trim)
            title = (author + " — " + content).strip(" —")[:120] if (author or content) else (network or "Tagembed post")

            # Image candidates
            image = f.get("postMediaFile") or f.get("postPicture") or f.get("image") or ""
            if not image:
                il = f.get("imageList") or []
                if isinstance(il, list) and il:
                    image = il[0]

            # Link candidates (absolute only)
            link = ""
            for k in ("CTAurl", "postLinkUrl", "postUrl"):
                cand = f.get(k) or ""
                if isinstance(cand, str) and cand.startswith(("http://", "https://")):
                    link = cand
                    break

            # Date (epoch seconds is typical)
            dt = None
            ts = f.get("postCreatedAt") or f.get("postTimeStamp")
            try:
                if ts is not None:
                    dt = datetime.utcfromtimestamp(int(ts))
            except Exception:
                dt = None

            out.append({
                "Title": title or (network or "Tagembed post"),
                "DateText": dt.strftime("%b %d, %Y") if dt else "",
                "Date": dt,
                "Link": link,
                "Image": image or "",
                "Summary": content,
                "Source": f"Tagembed Widget {widget_url.split('/')[-1].split('?')[0]}"
                          + (f" ({network})" if network else "")
            })
        return out

    # ---- Playwright session ----
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
        )

        captured = []
        seen_batches = set()

        def on_response(resp):
            url = resp.url
            if "api.tagembed.com" not in url:
                return
            try:
                j = resp.json()
            except Exception:
                return
            # Expect structure: {"body": {"feeds": [...]}}
            body = j.get("body") or {}
            feeds = body.get("feeds") or body.get("Posts")
            if not feeds:
                return
            # De-dupe batches by a simple hash of feed IDs + count
            ids = tuple(sorted([str(x.get("postId") or x.get("_id") or x.get("postLinkUrl") or x.get("CTAurl") or "") for x in feeds]))
            sig = (len(feeds), hash(ids))
            if sig in seen_batches:
                return
            seen_batches.add(sig)
            captured.extend(feeds)

        context.on("response", on_response)
        page = context.new_page()

        page.goto(widget_url, wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(1500)  # tiny buffer for late XHRs

        # Try to click "Load more" a few times to get additional pages
        # Common selectors used by Tagembed themes:
        load_more_selectors = [
            'button:has-text("Load more")',
            'button:has-text("Load More")',
            ".taLoadMoreBtn",
            ".load-more",
            "button.loadMore",
        ]
        clicks = 0
        while clicks < max_clicks and len(captured) < max_posts:
            clicked = False
            for sel in load_more_selectors:
                try:
                    btn = page.locator(sel)
                    if btn.count() > 0 and btn.first.is_visible():
                        btn.first.click()
                        page.wait_for_timeout(1200)
                        clicked = True
                        clicks += 1
                        break
                except Exception:
                    continue
            if not clicked:
                # Some widgets paginate on scroll
                try:
                    page.mouse.wheel(0, 2000)
                    page.wait_for_timeout(900)
                    clicks += 1
                    continue
                except Exception:
                    break

        # Final buffer to catch trailing requests
        page.wait_for_timeout(1500)
        context.close()
        browser.close()

    # Map & de-dupe items
    items = map_feeds(captured)

    # De-dupe by (Link, Title) or fallback hash
    seen = set()
    deduped = []
    for it in items:
        key = (it.get("Link"), it.get("Title"))
        if not key[0] and not key[1]:
            key = (it.get("Image"), it.get("DateText"))
        if key not in seen:
            deduped.append(it)
            seen.add(key)

    # Sort newest first
    deduped.sort(key=lambda x: x["Date"] or datetime(1970,1,1), reverse=True)

    # Truncate to max_posts
    if max_posts and len(deduped) > max_posts:
        deduped = deduped[:max_posts]

    return deduped
def scrape_splicesleeve_events():
    url = "https://www.splicesleeve.com/events"
    response = requests.get(url, headers=HEADERS, verify=False)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")
    events_data = []

    # Each event block
    event_blocks = soup.find_all("div", class_="box_wrapper")

    for block in event_blocks:
        # Description (used as Title base)
        description = block.find("div", class_="description")
        description_text = description.get_text(strip=True) if description else ""

        # Start and End dates
        start_date = block.find("div", class_="data-inizio")
        start_text = start_date.get_text(strip=True).replace("Start:", "").strip() if start_date else ""

        end_date = block.find("div", class_="data-fine")
        end_text = end_date.get_text(strip=True).replace("End:", "").strip() if end_date else ""

        # Month and Year
        month = block.find("div", class_="data-evento-destra")
        month_text = month.get_text(strip=True) if month else ""

        year = block.find("div", class_="data-evento-destra-2")
        year_text = year.get_text(strip=True) if year else ""

        # Image (optional)
        img_tag = block.find("img")
        image_url = img_tag["src"] if img_tag and img_tag.has_attr("src") else ""

        # Link (fixed for all)
        link = "https://www.splicesleeve.com/events"

        # Combine Title: description + start + end
        title_combined = f"{description_text} start date {start_text} end date {end_text}"

        # DateText and Date from month/year
        datetime_str = f"{month_text} {year_text}"

        # Append in requested format
        events_data.append({
            "Title": title_combined,
            "DateText": datetime_str,
            "Date": datetime_str,
            "Link": link,
            "Image": image_url,
            "Summary": description_text,
            "Source": "nmb splice sleeve"
        })

    return events_data


def scrape_armastek():
    """
    Scrapes SPC "Armastek" LTD news (composite/GFRP reinforcement manufacturer,
    competitor in the Middle East/CIS region) from https://armastek.net/news/

    Primary method: parse the WordPress category RSS feed (structured & stable,
    unaffected by theme markup changes):
        https://armastek.net/category/news/feed/
    Fallback method: parse the HTML listing page directly in case the feed is
    ever unavailable, using a "Read More" anchor-based heuristic (the site's
    news listing uses "Read More" links per article, same as Moment Solutions
    above).
    """
    base_url = "https://armastek.net"
    feed_url = f"{base_url}/category/news/feed/"
    listing_url = f"{base_url}/news/"
    articles_data = []

    # ---------- Primary: RSS feed ----------
    try:
        resp = requests.get(feed_url, headers=HEADERS, verify=False, timeout=30)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "xml")
        items = soup.find_all("item")

        for it in items:
            title_tag = it.find("title")
            title = title_tag.get_text(strip=True) if title_tag else ""

            link_tag = it.find("link")
            link = link_tag.get_text(strip=True) if link_tag else ""

            # Date (RFC 822 pubDate, e.g. "Thu, 11 Jun 2026 00:00:00 +0000")
            date_text = ""
            article_date = None
            pubdate_tag = it.find("pubDate")
            if pubdate_tag:
                date_text = pubdate_tag.get_text(strip=True)
                try:
                    article_date = parsedate_to_datetime(date_text)
                except Exception:
                    article_date = None
            # Fallback: date embedded in the permalink (/YYYY/MM/DD/slug/)
            if article_date is None and link:
                m = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", link)
                if m:
                    try:
                        article_date = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                        date_text = date_text or article_date.strftime("%Y-%m-%d")
                    except Exception:
                        article_date = None

            # Full content (used to pull the first image + as summary fallback)
            content_tag = it.find("content:encoded") or it.find("encoded")
            content_html = content_tag.get_text() if content_tag else ""

            image_url = ""
            if content_html:
                csoup = BeautifulSoup(content_html, "html.parser")
                img = csoup.find("img")
                if img:
                    image_url = img.get("src") or img.get("data-src") or ""
                    if image_url.startswith("/"):
                        image_url = urljoin(base_url, image_url)

            # Description / excerpt
            desc_tag = it.find("description")
            summary = desc_tag.get_text(strip=True) if desc_tag else ""
            if not summary and content_html:
                csoup = BeautifulSoup(content_html, "html.parser")
                p = csoup.find("p")
                summary = p.get_text(strip=True) if p else ""

            articles_data.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date,
                "Link": link,
                "Image": image_url,
                "Summary": summary,
                "Source": "Armastek"
            })

        if articles_data:
            return articles_data

    except Exception:
        pass  # fall through to HTML fallback

    # ---------- Fallback: parse the HTML listing page ----------
    try:
        resp = requests.get(listing_url, headers=HEADERS, verify=False, timeout=30)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "html.parser")

        read_more_links = soup.find_all(
            "a",
            string=lambda s: isinstance(s, str) and "read more" in s.lower()
        )

        DATE_PAT = re.compile(r"(\d{1,2}\s+[A-Za-z]+\s+\d{4})")

        for a in read_more_links:
            href = (a.get("href") or "").strip()
            link = urljoin(base_url, href) if href else ""

            # Walk up to find a container holding title/date/summary/img
            container = a
            for _ in range(6):
                if not container or not getattr(container, "parent", None):
                    break
                container = container.parent
                if container.find(["h1", "h2", "h3", "h4"]):
                    break

            title = ""
            for tag in ["h1", "h2", "h3", "h4"]:
                t = container.find(tag) if container else None
                if t and t.get_text(strip=True):
                    title = t.get_text(strip=True)
                    break

            date_text = ""
            article_date = None
            block_text = container.get_text(" ", strip=True) if container else ""
            m = DATE_PAT.search(block_text)
            if m:
                date_text = m.group(1)
                for fmt in ("%d %B %Y", "%d %b %Y"):
                    try:
                        article_date = datetime.strptime(date_text, fmt)
                        break
                    except Exception:
                        continue

            image_url = ""
            img = container.find("img") if container else None
            if img:
                image_url = img.get("src") or img.get("data-src") or ""
                if image_url.startswith("/"):
                    image_url = urljoin(base_url, image_url)

            summary = ""
            if container:
                p = container.find("p")
                if p:
                    summary = p.get_text(strip=True)

            articles_data.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date,
                "Link": link,
                "Image": image_url,
                "Summary": summary,
                "Source": "Armastek"
            })

        # De-dup by link
        seen, deduped = set(), []
        for item in articles_data:
            if item["Link"] and item["Link"] not in seen:
                deduped.append(item)
                seen.add(item["Link"])
        return deduped

    except Exception:
        return articles_data


# ---- Sandvik Mining ----

KNOWN_CATEGORIES = [
    "Press releases (regulatory)",
    "Press release",
    "News",
]

DATE_PREFIX_RE = re.compile(
    r"^(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{2}:\d{2})\s*-\s*"
)

ARTICLE_LINK_RE = re.compile(r"/news-and-media/news-archive/\d{4}/\d{2}/")


def scrape_sandvik_mining():

    base_url = "https://www.mining.sandvik/en/news-and-media/news-archive/"

    LOGO_URL = (
        "https://raw.githubusercontent.com/"
        "passakornDextra/competitorWatch/main/logos/Sandvik_16x9.png"
    )

    articles_data = []

    try:
        resp = requests.get(base_url, headers=HEADERS, verify=False, timeout=30)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # 1) Find every article link in the results list.
        #    The site renders each result as an <a href="...YYYY/MM/slug/">
        #    wrapping the date, category, title and summary.
        links = soup.find_all("a", href=ARTICLE_LINK_RE)

        seen_hrefs = set()

        for a in links:
            href = a.get("href", "").strip()
            if not href or href in seen_hrefs:
                continue
            seen_hrefs.add(href)

            if href.startswith("/"):
                href = "https://www.mining.sandvik" + href

            title = None
            summary = None
            date_text = None
            category = None

            # 2) Prefer structural extraction: heading tag = title,
            #    paragraph tag = summary, if the markup gives us that.
            heading_tag = a.find(["h1", "h2", "h3", "h4", "h5"])
            para_tag = a.find("p")

            if heading_tag:
                title = heading_tag.get_text(strip=True)
            if para_tag:
                summary = para_tag.get_text(strip=True)

            full_text = " ".join(a.get_text(" ", strip=True).split())

            # 3) Pull the leading "19 Aug 07:00 - " date/time prefix.
            date_match = DATE_PREFIX_RE.match(full_text)
            remainder = full_text
            if date_match:
                date_text = date_match.group(1)
                remainder = full_text[date_match.end():]

            # 4) Strip the known category label off the front of what's left.
            for cat in KNOWN_CATEGORIES:
                if remainder.startswith(cat):
                    category = cat
                    remainder = remainder[len(cat):].strip()
                    break

            # 5) If we didn't get title/summary structurally, fall back to
            #    the text remainder as the title only (safer than guessing
            #    a wrong split point between title and summary).
            if not title:
                title = remainder if not summary else remainder.replace(summary, "").strip()
            if title:
                title = title.strip()

            # 6) Parse a real datetime from the URL year/month + day/month text.
            article_date = None
            try:
                url_match = re.search(r"/(\d{4})/(\d{2})/", href)
                if url_match and date_text:
                    year = url_match.group(1)
                    day_month = re.search(r"(\d{1,2}\s+[A-Za-z]+)", date_text)
                    if day_month:
                        article_date = datetime.strptime(
                            f"{day_month.group(1)} {year}", "%d %b %Y"
                        )
            except Exception:
                pass

            articles_data.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date,
                "Link": href,
                "Image": LOGO_URL,
                "Summary": summary,
                "Source": "Sandvik Mining",
            })

        return articles_data

    except Exception as e:
        print(f"Sandvik Mining scraper error: {e}")
        return []


# ---- Jennmar ----
# NOTE: regexes are defined *inside* the function (not at module level) so
# they can never again silently get dropped when copy-pasting into a
# combined scraper file, like happened last time.

def scrape_jennmar():

    DATE_RE = re.compile(r"^\d{1,2}\s+[A-Za-z]{3}\s+\d{4}$")
    ARTICLE_HREF_RE = re.compile(r"^/news/[a-z0-9\-]+/?$", re.IGNORECASE)

    base_url = "https://www.jennmar.com/news"

    LOGO_URL = (
        "https://raw.githubusercontent.com/"
        "passakornDextra/competitorWatch/main/logos/Jennmar_16x9.png"
    )

    articles_data = []

    try:
        resp = requests.get(base_url, headers=HEADERS, verify=False, timeout=30)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # Each article's "Learn More" link points to the real article URL
        # (e.g. /news/jennmar-acquires-weber-mining-tunnelling). We match on
        # the href pattern rather than the link text ("Learn More" is often
        # wrapped in a nested <span>, which breaks a string= text match),
        # then walk up to its card container to pull the date, title (h3)
        # and summary (p) that sit alongside it.
        all_links = soup.find_all("a", href=True)
        seen_hrefs = set()

        for link in all_links:
            raw_href = link.get("href", "").strip()
            if not raw_href:
                continue

            # Normalize to a path for matching, then build the full URL.
            path = raw_href
            if path.startswith("https://www.jennmar.com"):
                path = path[len("https://www.jennmar.com"):]
            elif path.startswith("http"):
                continue  # external link, skip

            if not ARTICLE_HREF_RE.match(path):
                continue

            href = "https://www.jennmar.com" + path
            if href in seen_hrefs:
                continue
            seen_hrefs.add(href)

            # Walk up to the nearest ancestor that also contains the
            # heading + date + summary for this same article card.
            container = link.parent
            depth = 0
            heading_tag = None
            while container and depth < 6:
                heading_tag = container.find(["h1", "h2", "h3", "h4"])
                if heading_tag:
                    break
                container = container.parent
                depth += 1

            if not container:
                continue

            title = heading_tag.get_text(strip=True) if heading_tag else None

            # Summary: first <p> in the container that isn't the date line.
            summary = None
            for p in container.find_all("p"):
                text = p.get_text(strip=True)
                if text and not DATE_RE.match(text):
                    summary = text
                    break

            # Date: look for a short text node matching "16 Jun 2026" pattern
            # anywhere in the container.
            date_text = None
            for text_node in container.stripped_strings:
                if DATE_RE.match(text_node):
                    date_text = text_node
                    break

            article_date = None
            if date_text:
                try:
                    article_date = datetime.strptime(date_text, "%d %b %Y")
                except Exception:
                    pass

            articles_data.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date,
                "Link": href,
                "Image": LOGO_URL,
                "Summary": summary,
                "Source": "Jennmar",
            })

        return articles_data

    except Exception as e:
        print(f"Jennmar scraper error: {e}")
        return []

def scrape_julisling():
 
    # e.g. "Sep. 04, 2025" / "Jul. 04, 2025" / "Jan. 16, 2025"
    DATE_RE = re.compile(r"^[A-Za-z]{3}\.\s+\d{1,2},\s+\d{4}$")
 
    # Article pages live at /news/<slug>.html. Slugs can contain commas,
    # colons, and periods (titles are slugified as-is), so we only exclude
    # the paginator pages (/news/index_2.html etc.) and require the path
    # to start with /news/ and end in .html.
    ARTICLE_HREF_RE = re.compile(r"^/news/(?!index_\d+\.html$)[^/]+\.html$", re.IGNORECASE)
 
    base_url = "https://www.julislings.com/news/"
 
    LOGO_URL = (
        "https://raw.githubusercontent.com/"
        "passakornDextra/competitorWatch/main/logos/Julisling_16x9.png"
    )
 
    articles_data = []
 
    try:
        resp = requests.get(base_url, headers=HEADERS, verify=False, timeout=30)
        resp.raise_for_status()
 
        soup = BeautifulSoup(resp.text, "html.parser")
 
        # Each article card has an image link, a title link, and a summary
        # link all pointing to the same /news/<slug>.html page. We match on
        # the href pattern (there's no reliable "Read More" text match since
        # it repeats across every card without distinguishing content), then
        # walk up to the nearest ancestor that also holds the date + title +
        # summary for that same card.
        all_links = soup.find_all("a", href=True)
        seen_hrefs = set()
 
        for link in all_links:
            raw_href = link.get("href", "").strip()
            if not raw_href:
                continue
 
            path = raw_href
            if path.startswith("https://www.julislings.com"):
                path = path[len("https://www.julislings.com"):]
            elif path.startswith("http"):
                continue  # external link, skip
 
            if not ARTICLE_HREF_RE.match(path):
                continue
 
            href = "https://www.julislings.com" + path
            if href in seen_hrefs:
                continue
            seen_hrefs.add(href)
 
            # Walk up to the nearest ancestor that also contains the
            # heading for this same article card.
            container = link.parent
            depth = 0
            heading_tag = None
            while container and depth < 6:
                heading_tag = container.find(["h1", "h2", "h3", "h4"])
                if heading_tag:
                    break
                container = container.parent
                depth += 1
 
            # Title: prefer the heading tag; fall back to this link's own
            # text/title attribute if no heading was found in the walk-up
            # (the title link itself may not be wrapped in a heading tag).
            if heading_tag:
                title = heading_tag.get_text(strip=True)
            else:
                title = link.get_text(strip=True) or link.get("title", "").strip()
                container = link.parent  # reset for date/summary search below
 
            if not container:
                continue
 
            # Summary: first <p> or <a> text in the container that isn't
            # the date line and isn't just the title repeated.
            summary = None
            for p in container.find_all(["p", "a"]):
                text = p.get_text(strip=True)
                if text and not DATE_RE.match(text) and text != title and text.lower() != "read more":
                    summary = text
                    break
 
            # Date: look for a short text node matching "Sep. 04, 2025".
            date_text = None
            for text_node in container.stripped_strings:
                if DATE_RE.match(text_node):
                    date_text = text_node
                    break
 
            article_date = None
            if date_text:
                try:
                    article_date = datetime.strptime(date_text, "%b. %d, %Y")
                except Exception:
                    pass
 
            # Image: first <img> src within the container, if present.
            img_tag = container.find("img")
            image_url = None
            if img_tag and img_tag.get("src"):
                src = img_tag["src"].strip()
                if src.startswith("http"):
                    image_url = src
                elif src.startswith("/"):
                    image_url = "https://www.julislings.com" + src
 
            articles_data.append({
                "Title": title,
                "DateText": date_text,
                "Date": article_date,
                "Link": href,
                "Image": image_url or LOGO_URL,
                "Summary": summary,
                "Source": "Julisling",
            })
 
        return articles_data
 
    except Exception as e:
        print(f"Julisling scraper error: {e}")
        return []

COMPETITOR_SOURCES = [
    ("Ancon", scrape_ancon),
    ("nVent LENTON", scrape_nvent_lenton),
    ("Dywidag", scrape_dywidag_selenium),
    ("Anker Schroeder", scrape_anker_schroeder),
    ("SAH Annahutte", scrape_annahutte_selenium_all),
    ("Moment", scrape_moment_latest_news),
    ("Macalloy", scrape_macalloy),
    ("Williams Form", scrape_williams_form),
    ("FiReP Minova", scrape_minova_apac_news),
    ("MST Bar", scrape_tagembed_widget_headless),
    ("Mateenbar Pultron", scrape_mateenbar_and_pultron),
    ("nmb splice sleeve", scrape_splicesleeve_events),
    ("peikko", scrape_peikko),
    ("Armastek", scrape_armastek),
    ("Sandvik Mining", scrape_sandvik_mining),
    ("Jennmar", scrape_jennmar),
    ("Julisling", scrape_julisling)
]

def scrape_with_status(scrape_func, site_name):
    try:
        data = scrape_func()
        status = "success"
        count = len(data)
    except Exception as e:
        data = []
        status = f"error: {str(e)}"
        count = 0
    return data, {"Site": site_name, "Status": status, "ArticlesFound": count}


def _extract_date_from_url(url: str):
    if not isinstance(url, str):
        return None
    m = re.search(r'(19|20\d{2})[-/](0[1-9]|1[0-2])[-/](0[1-9]|[12]\d|3[01])', url)
    if m:
        y, mo, d = m.group(1), m.group(2), m.group(3)
        try:
            return pd.Timestamp(f'{y}-{mo}-{d}', tz='UTC')
        except Exception:
            pass
    m = re.search(r'(19|20\d{2})[-/](0[1-9]|1[0-2])(?:/|$)', url)
    if m:
        y, mo = m.group(1), m.group(2)
        try:
            return pd.Timestamp(f'{y}-{mo}-01', tz='UTC')
        except Exception:
            pass
    return None

def _normalize_and_sort_dates(df: pd.DataFrame) -> pd.DataFrame:
    import pandas as pd
    import numpy as np

    # 1) Start from existing Date (may be dt/str/None) → coerce to proper UTC datetimes
    d = pd.to_datetime(df.get("Date"), errors="coerce", utc=True)

    # 2) Fallback: DateText (handle day-first when looks like d/m/Y or d-m-Y or d.m.Y)
    if "DateText" in df.columns:
        mask = d.isna() & df["DateText"].astype(str).str.strip().ne("")
        if mask.any():
            s = df.loc[mask, "DateText"].astype(str).str.strip()

            # Patterns like 01/10/2025, 01-10-2025, 01.10.2025 → parse as day-first
            dmy_mask = s.str.match(r"^\d{1,2}[\/\.\-]\d{1,2}[\/\.\-]\d{4}$")
            if dmy_mask.any():
                d.loc[s.index[dmy_mask]] = pd.to_datetime(
                    s[dmy_mask], errors="coerce", utc=True, dayfirst=True
                )

            # The rest (e.g., 'Sep 29, 2025', ISO, etc.) → general parser
            rest_idx = s.index[~dmy_mask]
            if len(rest_idx) > 0:
                d.loc[rest_idx] = pd.to_datetime(
                    s.loc[rest_idx], errors="coerce", utc=True
                )

    # 3) Fallback: parse from Link (YYYY-MM-DD / YYYY/MM/DD / YYYY-MM in URL)
    if "Link" in df.columns:
        mask2 = d.isna() & df["Link"].astype(str).str.strip().ne("")
        if mask2.any():
            extracted = df.loc[mask2, "Link"].map(_extract_date_from_url)
            d.loc[mask2] = pd.to_datetime(extracted, errors="coerce", utc=True)

    # Ensure final dtype is datetimetz[UTC]
    d = pd.to_datetime(d, errors="coerce", utc=True)
    df["DateParsed"] = d

    # 4) Strict ISO string (YYYY-MM-DD). NaT → ""
    df["DateISO"] = ""
    has_dt = df["DateParsed"].notna()
    if has_dt.any():
        df.loc[has_dt, "DateISO"] = df.loc[has_dt, "DateParsed"].dt.strftime("%Y-%m-%d")

    # 5) Sort newest → oldest (stable tiebreakers on Source, Title)
    df.sort_values(
        ["DateParsed", "Source", "Title"],
        ascending=[False, True, True],
        inplace=True,
        kind="mergesort",
    )
    df.reset_index(drop=True, inplace=True)
    return df


# ---- Keep saved articles when a source fails or returns nothing ----
EXPORT_CSV = "export_combined.csv"

# Status "Site" name -> "Source" value written in export_combined.csv (when different)
STATUS_TO_SOURCE = {
    "Moment": "Moment (Leviat)",
    "peikko": "Peikko",
    "MST Bar": "Tagembed Widget 298372",
}


def _load_previous_export(path=EXPORT_CSV):
    """Rows from the last saved export (the file committed by the previous run)."""
    import os
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        prev = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    except Exception as e:
        print(f"Could not read previous {path}: {e}")
        return pd.DataFrame()
    if "Source" not in prev.columns:
        return pd.DataFrame()
    # Drop empty placeholder rows (no title and no link)
    blank_title = prev["Title"].astype(str).str.strip() == "" if "Title" in prev.columns else False
    blank_link = prev["Link"].astype(str).str.strip() == "" if "Link" in prev.columns else False
    return prev[~(blank_title & blank_link)].copy()


def _saved_rows_for(prev, source_value, link_contains=None):
    if prev.empty:
        return []
    rows = prev[prev["Source"].astype(str).str.strip() == source_value]
    if link_contains:
        rows = rows[rows["Link"].astype(str).str.contains(link_contains, regex=False)]
    out = []
    for rec in rows.to_dict("records"):
        rec.pop("DateParsed", None)
        rec.pop("DateISO", None)
        out.append(rec)
    return out


def _merge_saved(current, saved):
    """Add saved rows that are not already present (same Link, or same Title when no Link)."""
    def key(a):
        link = str(a.get("Link") or "").strip()
        return link if link else "title:" + str(a.get("Title") or "").strip()
    seen = {key(a) for a in current}
    merged = list(current)
    added = 0
    for a in saved:
        k = key(a)
        if k in seen:
            continue
        seen.add(k)
        merged.append(a)
        added += 1
    return merged, added


def scrape_all_and_export_csv():
    previous_export = _load_previous_export()
    all_articles = []
    status_list = []
    for name, func in COMPETITOR_SOURCES:
        data, status = scrape_with_status(func, name)
        data = list(data or [])
        source_value = STATUS_TO_SOURCE.get(name, name)
        failed = str(status["Status"]).startswith("error")
        fresh_count = len(data)

        # Partial failure: Mateenbar Pultron combines two websites. If only one of
        # them failed (or returned nothing), keep that website's saved articles.
        if name == "Mateenbar Pultron" and not failed:
            sub = getattr(scrape_mateenbar_and_pultron, "last_subsite_results", {}) or {}
            notes = []
            for part, dom in (("Pultron", "pultron.com"), ("Mateenbar", "mateenbar.com")):
                state = sub.get(part, "")
                part_failed = str(state).startswith("error")
                part_empty = state == "ok" and sub.get(part + "_count", 0) == 0
                if part_failed or part_empty:
                    saved = _saved_rows_for(previous_export, source_value, dom)
                    data, added = _merge_saved(data, saved)
                    reason = state if part_failed else "returned 0 articles"
                    notes.append(f"{part} {reason}; kept {added} saved {part} articles")
            if notes:
                status["Status"] = "partial: " + "; ".join(notes)

        # Whole source failed or returned 0 articles: keep its last saved articles.
        if failed or len(data) == 0:
            saved = _saved_rows_for(previous_export, source_value)
            data, added = _merge_saved(data, saved)
            if not failed:
                status["Status"] = "returned 0 articles"
            status["Status"] = f'{status["Status"]}; kept {added} saved articles'

        # Translate Annahütte just before adding
        # Only translate freshly scraped SAH articles; saved rows are kept as they were.
        if name == "SAH Annahutte" and not failed and fresh_count > 0:
            for article in data:
                try:
                    article["Title"] = GoogleTranslator(source='de', target='en').translate(article["Title"])
                except Exception:
                    pass
                try:
                    if article["Summary"]:
                        article["Summary"] = GoogleTranslator(source='de', target='en').translate(article["Summary"])
                except Exception:
                    pass

        all_articles.extend(data)
        status_list.append(status)

    df = pd.DataFrame(all_articles)
    df = _normalize_and_sort_dates(df)   # date-only normalization & sorting
    df.to_csv("export_combined.csv", index=False, encoding="utf-8-sig")

    df_status = pd.DataFrame(status_list)
    df_status.to_csv("scrape_status.csv", index=False, encoding="utf-8-sig")

    print('\nData exported to "export_combined.csv" and "scrape_status.csv".')

if __name__ == "__main__":
    scrape_all_and_export_csv()

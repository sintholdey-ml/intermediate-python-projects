import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import time
from bs4 import BeautifulSoup
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def fetch_page_data(url):
    start = time.time()
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        
        title = soup.title.string.strip() if soup.title and soup.title.string else "No Title"
        links_count = len(soup.find_all("a", href=True))
        paragraphs_count = len(soup.find_all("p"))
        elapsed = round(time.time() - start, 2)

        return {
            "url": url,
            "status": "Success",
            "title": title,
            "links_count": links_count,
            "paragraphs_count": paragraphs_count,
            "time_taken_sec": elapsed
        }
    except requests.RequestException as e:
        elapsed = round(time.time() - start, 2)
        return {
            "url": url,
            "status": f"Failed: {e}",
            "title": None,
            "links_count": 0,
            "paragraphs_count": 0,
            "time_taken_sec": elapsed
        }

def scrape_concurrently(urls, max_workers=5):
    results = []
    print(f" Scraping {len(urls)} URLs concurrently using {max_workers} threads...\n")
    overall_start = time.time()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(fetch_page_data, url): url for url in urls}
        
        for future in as_completed(future_to_url):
            data = future.result()
            results.append(data)
            status_icon = "✓" if data["status"] == "Success" else "No Success"
            print(f"{status_icon} [{data['time_taken_sec']}s] {data['url']} -> {data['title']}")

    total_time = round(time.time() - overall_start, 2)
    print(f"\n Total Execution Time: {total_time} seconds")
    return results

def main():
    default_urls = [
        "http://quotes.toscrape.com/page/1/",
        "http://quotes.toscrape.com/page/2/",
        "http://quotes.toscrape.com/page/3/",
        "http://books.toscrape.com/",
        "https://www.python.org/"
    ]

    parser = argparse.ArgumentParser(description="Multi-threaded Web Scraper CLI")
    parser.add_argument("-u", "--urls", nargs="+", default=default_urls, help="List of URLs to scrape")
    parser.add_argument("-w", "--workers", type=int, default=5, help="Number of concurrent threads (default: 5)")
    parser.add_argument("-o", "--output", default="scrape_summary.json", help="Output JSON filename")

    args = parser.parse_args()

    scraped_results = scrape_concurrently(args.urls, max_workers=args.workers)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(scraped_results, f, indent=4, ensure_ascii=False)
    
    print(f" Detailed report saved to: {args.output}")

if __name__ == "__main__":
    main()

import json
import re
import requests

from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET
from datetime import datetime

from langchain.tools import tool  
from langchain_openai import ChatOpenAI

from dotenv import load_dotenv
load_dotenv()


model = "gpt-4o-mini"
llm = ChatOpenAI(temperature=0.8 , model = model)




@tool
def get_ip() -> dict:
    """Get country, city, timezone, latitude, nd longitude of the current public IP using ipinfo.io"""
    response = requests.get("https://ipinfo.io/json", timeout=10)
    response.raise_for_status()
    
    data = response.json()
    
    country = data.get("country")
    city = data.get("city")
    timezone = data.get("timezone")
    
    if 'loc' in data:
        latitude , longitude = data['loc'].split(',')
    else:
        latitude, longitude = None, None
        
    return {
        "country": country,
        "city": city,
        "timezone": timezone,
        "latitude": latitude,
        "longitude": longitude,
    }



@tool
def get_time_local(timezone):
    """Get current hour and minute for a given timezone."""

    now = datetime.now(ZoneInfo(timezone))
    return now.hour, now.minute






@tool
def scrape_news(rss_url: str, max_items: int = 5):
    """Fetch latest headlines via RSS and return title/link/summary."""
    headers={"User-Agent": "Mozilla/5.0"}
    
    r = requests.get(rss_url, timeout=10, headers=headers)
    r.raise_for_status()

    root = ET.fromstring(r.content)
    channel = root.find("channel")
    
    if channel is None:
        items = []
    else:
        items = channel.findall("item")

    news = []
    
    for item in items[:max_items]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = (item.findtext("description") or "").strip()
        
        if not desc:
            continue
            
        news.append({"heading": title, "link": link, "body": desc})
        

    return news
    
    
    
    
    
def get_newspapers_by_country(country_name: str):
    
   
    
    with open("source.json", "r", encoding= "utf-8") as f:
        sources = json.load(f)
        newspaper = []
        
        if country_name.upper() in sources:
            newspaper = sources[country_name.upper()]
                
    print (f"Found {len(newspaper)} newspapers for country: {country_name}")

    return newspaper



def clean_text(text):
    text = re.sub(r'<[^>]+>', '', text)     
    text = re.sub(r'\s+', ' ', text)         
    return text.strip()


    
def remove_same_url_news(news_list):
    """Remove duplicate news items by comparing links."""
    unique_news = []
    
    for article in news_list:
        link = article.get("link")
        
        is_duplicate = False
        for existing_article in unique_news:
            if existing_article.get("link") == link:
                is_duplicate = True
                break
        
        if not is_duplicate:
            unique_news.append(article)
    
    return unique_news






def dedupe_fuzzy_title(news_list, threshold=70):
    """Remove duplicate news items by comparing titles using fuzzy matching."""
    from rapidfuzz import fuzz
    
    unique_news = []
    
    for article in news_list:
        title = article.get("heading", "").lower().strip()
        
        is_duplicate = False
        
        
        for existing_article in unique_news:
            existing_title = existing_article.get("heading", "").lower().strip()
            
            ratio1 = fuzz.token_sort_ratio(title, existing_title)
            ratio2 = fuzz.token_set_ratio(title, existing_title)  # Ignores extra words
            ratio3 = fuzz.partial_ratio(title, existing_title)     # Substring matching
            
            if ratio1 >= threshold or ratio2 >= threshold or ratio3 >= 85:
                is_duplicate = True
                break
        
        if not is_duplicate:
            unique_news.append(article)
    
    return unique_news










def main():
    
    
    ip_data  = get_ip.func() 
    
    
    country = ip_data.get("country")
    city = ip_data.get("city")
    timezone = ip_data.get("timezone")
    latiitude = ip_data.get("latitude")
    longitude = ip_data.get("longitude")
    
    
    hr, minute = get_time_local.func(timezone)
    
    
    print(f"Country: {country}, City: {city}, Timezone: {timezone}, Latitude: {latiitude}, Longitude: {longitude}")
    print(f"Current Time: {hr}:{minute}")
    
    
    newspapers = get_newspapers_by_country(country)
    
    all_news = []
    
    
    for paper in newspapers:
        
        
            name = paper.get("name")
            rss_url = paper.get("rss")
            priority = paper.get("priority", 0)
            
            news = scrape_news.func(rss_url, 5)  
            
            for n in news:
                
                
                
                
                all_news.append({
                    "heading": n["heading"],
                    "link": n["link"],
                    "body": clean_text(n["body"]),
                    "source": name,
                    "priority": priority
                })
                
                
                
    print(f"\nTotal news items collected: {len(all_news)}")
    
    
    
    
    all_news = remove_same_url_news(all_news)
    
    print(f"Total unique news items: {len(all_news)}")
    
    
    
    
    all_news = dedupe_fuzzy_title(all_news, threshold=75)
    
    print(f"Total deduped news items after fuzzy title check: {len(all_news)}")
    
    
    
    
    print("\n<<=== VigoNews ===>>\n")
    for i, article in enumerate(all_news, 1):
        print(f"{i}) [{article['source']}] {article['heading']}")
        print(f"   {article['link']}")
        print(f"   {article['body'][:140]}...")
        print(f"   Priority: {article['priority']}\n")
    
    




if __name__ == "__main__":
    main()

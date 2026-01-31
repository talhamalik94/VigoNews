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
        
        # Skip items without description
        if not desc:
            continue
            
        news.append({"heading": title, "link": link, "body": desc})
        
    # print(f"Scraped {len(news)} news items.")
    # print(news)

    return news
    
    
    
    
    
#this will take country name as input and return the name, type, rss, language, priority of all newspaper for that country from source.json
def get_newspapers_by_country(country_name: str):
    
    with open("source.json", "r", encoding= "utf-8") as f:
        sources = json.load(f)
        newspaper = []
        
        if country_name.upper() in sources:
            newspaper = sources[country_name.upper()]
                
    print (f"Found {len(newspaper)} newspapers for country: {country_name}")

    return newspaper



def clean_text(text):
    text = re.sub(r'<[^>]+>', '', text)     # Remove HTML tags
    text = re.sub(r'\s+', ' ', text)         # Replace multiple spaces with one
    return text.strip()


    
    
    


def main():
    
    
    ip_data  = get_ip.invoke({})
    
    
    country = ip_data.get("country")
    city = ip_data.get("city")
    timezone = ip_data.get("timezone")
    latiitude = ip_data.get("latitude")
    longitude = ip_data.get("longitude")
    
    
    hr, minute = get_time_local.invoke({"timezone" : timezone})
    
    
    print(f"Country: {country}, City: {city}, Timezone: {timezone}, Latitude: {latiitude}, Longitude: {longitude}")
    print(f"Current Time: {hr}:{minute}")
    
    
    newspapers = get_newspapers_by_country(country)
    
    for paper in newspapers:
        name = paper.get("name")
        rss_url = paper.get("rss")
        if not rss_url:
            continue
        
        print(f"\n=== {name} ===")  
        news = scrape_news.invoke({"rss_url": rss_url, "max_items": 10})
        
        news = [
            {
                "heading": n["heading"],
                "link": n["link"],
                "body": clean_text(n["body"])
            }
            for n in news
        ]
        
        if not news:
            print("No articles with descriptions available.")
            continue
        
        for i, n in enumerate(news[:5], 1):
            print(f"\n{i}) {n['heading']}\n   {n['link']}\n   {n['body'][:140]}...")
    
    
    
    #below peice is doing what:? Ans: 
    # for np in newspapers:
    #     news = scrape_news.invoke({"max_items": 3})
    #     print (f"\n\nNews from {np['name']} ({np['rss']}):")
    #     for i, index in enumerate(news, 3):
    #         print(f"\n{i}  {index['heading']}\n   {index['link']}\n   {index['body'][:140]}...")
    


if __name__ == "__main__":
    main()

import time
from cache import CACHE, cache_key
from pymongo import MongoClient
import asyncio
from dotenv import load_dotenv
import os
load_dotenv()
# --------------------------
# MongoDB setup
# --------------------------

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = "CAG_CHATBOT"   # change this
client = MongoClient(MONGO_URI)
db = client[DB_NAME]

# --------------------------
# Tool Wrapper
# --------------------------
def ts():
    return f"[{int(time.time())}]"

class Tool:
    def __init__(self, name, fn, description="", postprocess="none"):
        self.name = name
        self.fn = fn
        self.description = description
        self.postprocess = postprocess

TOOL_REGISTRY = {}

def register_tool(tool: Tool):
    TOOL_REGISTRY[tool.name] = tool
    TOOL_REGISTRY[tool.name.replace("_", "-")] = tool
    print(f"{ts()} [tools] ✅ Registered tool: {tool.name} and {tool.name.replace('_','-')}")

# --------------------------
# Example demo tools (cached)
# --------------------------
async def fetch_price(symbol: str):
    print(f"{ts()} [tools:fetch_price] 🔹 Fetching price for {symbol}")
    key = cache_key("price", symbol=symbol)
    val = CACHE.get(key)
    if val:
        print(f"{ts()} [tools:fetch_price] ✅ Cache hit: {val}")
        return val

    data = {"symbol": symbol, "ltp": 2734.5}  # fake API
    CACHE.set(key, data, ttl=10)
    print(f"{ts()} [tools:fetch_price] ✅ Cache miss, returning: {data}")
    return data

async def fetch_news(symbol: str):
    print(f"{ts()} [tools:fetch_news] 🔹 Fetching news for {symbol}")
    data = {"symbol": symbol, "news": [f"{symbol} hits record high today."]}
    print(f"{ts()} [tools:fetch_news] ✅ Returning: {data}")
    return data

# --------------------------
# Mongo-backed tools
# --------------------------
def get_company_details(company_name: str, fields=None):
    """
    Fetch company details (about the company, financial/shareholding details)
    from the `AllAboutUsAndBusinessModel` collection in MongoDB.

    Args:
        company_name (str): The company name (case-insensitive regex match on NSE symbol).
        fields (list[str] | None): Optional specific fields to project.

    Returns:
        dict | None: Document with requested fields, or None if not found.
    """
    COLLECTION_NAME = "AboutUsAndBusinessModel"
    collection = db[COLLECTION_NAME]

    # Default projection if none specified
    doc = collection.find_one(
        {"symbolmap.NSE": {"$regex": f"^{company_name}$", "$options": "i"}},
        {"_id": 0, "aboutus": 1}
    )
    if doc:
        print(f"{ts()} [tools:get_company_details] ✅ Found record for {company_name}")
        return doc
    else:
        print(f"{ts()} [tools:get_company_details] ⚠️ No record found for {company_name}")
        return None



def get_latest_announcements(symbol: str, limit: int = 5):
    """
    Fetch the latest stock exchange announcements for a given symbol
    from the `AllAnnouncements` collection in MongoDB.

    Args:
        symbol (str): NSE or BSE symbol of the company.
        limit (int): Number of announcements to fetch (default: 5).

    Returns:
        list[dict]: List of announcements, or empty list if none found.
    """
    COLLECTION_NAME = "AllAnnouncements"
    collection = db[COLLECTION_NAME]

    query = {
        "$or": [
            {"Symbolmap.BSE": symbol},
            {"Symbolmap.NSE": symbol}
        ]
    }

    print(f"{ts()} [tools:get_latest_announcements] 🔹 Query: {query}, Limit: {limit}")
    results = list(collection.find(query).sort("DateTime", -1).limit(limit))

    if results:
        print(f"{ts()} [tools:get_latest_announcements] ✅ Found {len(results)} records")
        return results
    else:
        print(f"{ts()} [tools:get_latest_announcements] ⚠️ No announcements found for {symbol}")
        return []


def get_research_reports(company_name: str = None, sector: str = None, limit: int = 3):
    """
    Fetch research reports for a company or sector
    from the `ResearchReports` collection in MongoDB.

    Args:
        company_name (str | None): Company name (optional).
        sector (str | None): Sector name (optional).
        limit (int): Number of reports to fetch (default: 3).

    Returns:
        list[dict]: List of research reports, or empty list if none found.
    """
    COLLECTION_NAME = "ResearchReports"
    collection = db[COLLECTION_NAME]

    query = {}
    if company_name:
        query["company_names"] = company_name
    if sector:
        query["sector"] = sector

    print(f"{ts()} [tools:get_research_reports] 🔹 Query: {query}, Limit: {limit}")
    results = list(collection.find(query).sort("published_date", -1).limit(limit))

    if results:
        print(f"{ts()} [tools:get_research_reports] ✅ Found {len(results)} records")
        return results
    else:
        print(f"{ts()} [tools:get_research_reports] ⚠️ No research reports found")
        return []


def get_earnings_call_summary(company_name: str, quarter: int = None, year: str = None):
    """
    Fetch analysed earnings call transcripts for a company
    from the `AnalysedEarningCallTranscript` collection in MongoDB.

    Args:
        company_name (str): Company name (required).
        quarter (int | None): Fiscal quarter (optional).
        year (str | None): Fiscal year (optional).

    Returns:
        dict | None: Latest transcript if found, else None.
    """
    COLLECTION_NAME = "EarningCallTranscript"
    collection = db[COLLECTION_NAME]

    query = {"symbolmap.NSE": company_name}
    if quarter:
        query["quarter"] = quarter
    if year:
        query["year"] = year

    print(f"{ts()} [tools:get_earnings_call_summary] 🔹 Query: {query}")
    doc = collection.find_one(query, sort=[("analysis.result_date", -1)])

    if doc:
        print(f"{ts()} [tools:get_earnings_call_summary] ✅ Found record for {company_name}")
        return doc
    else:
        print(f"{ts()} [tools:get_earnings_call_summary] ⚠️ No earnings call found for {company_name}")
        return None


def get_technical_analysis(company_name: str, date: str = None):
    """
    Fetch the latest technical analysis summary for a company
    from the `AllTechnicalAnalysis` collection in MongoDB.

    Args:
        company_name (str): Company name.
        date (str | None): Optional date filter in YYYY-MM-DD format.

    Returns:
        dict | None: Latest technical analysis if found, else None.
    """
    COLLECTION_NAME = "AllTechnicalAnalysis"
    collection = db[COLLECTION_NAME]

    query = {"symbolmap.NSE": company_name}
    if date:
        query["content.date_ran"] = date

    print(f"{ts()} [tools:get_technical_analysis] 🔹 Query: {query}")
    doc = collection.find_one(query, sort=[("content.date_ran", -1)])

    if doc:
        print(f"{ts()} [tools:get_technical_analysis] ✅ Found record for {company_name}")
        return doc
    else:
        print(f"{ts()} [tools:get_technical_analysis] ⚠️ No technical analysis found for {company_name}")
        return None


# --------------------------
# Register tools
# --------------------------
register_tool(Tool("fetch_price", fetch_price, "Get LTP", postprocess="compress"))
register_tool(Tool("fetch_news", fetch_news, "Get news", postprocess="summarize"))

register_tool(Tool("get_company_details", get_company_details, "Fetch company financial/shareholding details"))
register_tool(Tool("get_latest_announcements", get_latest_announcements, "Retrieve latest stock exchange announcements"))
register_tool(Tool("get_research_reports", get_research_reports, "Fetch research reports for company or sector"))
register_tool(Tool("get_earnings_call_summary", get_earnings_call_summary, "Fetch earnings call transcripts with sentiment"))
register_tool(Tool("get_technical_analysis", get_technical_analysis, "Retrieve technical analysis summary"))
# register_tool(Tool("track_user_history", track_user_history, "Log user queries and responses"))
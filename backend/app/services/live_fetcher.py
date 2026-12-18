"""Live Play Store metadata/policy fetcher, real HTML policy extractor, and AndroidManifest.xml parser."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from html import unescape
from typing import Optional
from urllib.parse import parse_qs, urlparse

import httpx
from bs4 import BeautifulSoup

from .catalog import PERMISSION_CATALOG
from .document_processor import clean_extracted_text, extract_pdf_bytes


PLAY_CATEGORY_MAP: dict[str, str] = {
    "finance": "Payments & Finance",
    "business": "Payments & Finance",
    "food": "Food Delivery & Mobility",
    "maps": "Navigation & Maps",
    "navigation": "Navigation & Maps",
    "travel": "Food Delivery & Mobility",
    "communication": "Messaging & Social",
    "social": "Messaging & Social",
    "shopping": "Shopping & E-Commerce",
    "health": "Health & Fitness",
    "medical": "Health & Fitness",
    "education": "Education",
    "photography": "Photography & Scanner",
    "tools": "General Utility",
    "productivity": "General Utility",
}

MANIFEST_PERMISSION_ALIASES: dict[str, str] = {
    "ACCESS_FINE_LOCATION": "ACCESS_FINE_LOCATION",
    "ACCESS_BACKGROUND_LOCATION": "ACCESS_FINE_LOCATION",
    "ACCESS_COARSE_LOCATION": "ACCESS_COARSE_LOCATION",
    "READ_CONTACTS": "READ_CONTACTS",
    "WRITE_CONTACTS": "READ_CONTACTS",
    "READ_SMS": "READ_SMS",
    "RECEIVE_SMS": "READ_SMS",
    "READ_CALL_LOG": "READ_CALL_LOG",
    "PROCESS_OUTGOING_CALLS": "READ_CALL_LOG",
    "CAMERA": "CAMERA",
    "RECORD_AUDIO": "RECORD_AUDIO",
    "READ_EXTERNAL_STORAGE": "READ_MEDIA_IMAGES",
    "READ_MEDIA_IMAGES": "READ_MEDIA_IMAGES",
    "READ_MEDIA_VIDEO": "READ_MEDIA_IMAGES",
    "BODY_SENSORS": "BODY_SENSORS",
    "ACTIVITY_RECOGNITION": "BODY_SENSORS",
    "BLUETOOTH_SCAN": "BLUETOOTH_SCAN",
    "BLUETOOTH_CONNECT": "BLUETOOTH_SCAN",
    "POST_NOTIFICATIONS": "POST_NOTIFICATIONS",
    "GET_ACCOUNTS": "GET_ACCOUNTS",
}


def extract_clean_html_policy(html: str) -> tuple[str, Optional[str]]:
    """Extract readable main text and page title from an arbitrary privacy policy webpage."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None

    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside"]):
        tag.decompose()

    main_container = soup.find("main") or soup.find("article") or soup.body or soup
    raw_text = main_container.get_text(separator="\n")
    cleaned = clean_extracted_text(unescape(raw_text))
    return cleaned, title


async def fetch_url_content(url: str) -> tuple[str, Optional[str], str]:
    """Fetch a public URL (HTML or PDF) and return (cleaned_text, title, content_type)."""
    async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
        resp = await client.get(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
                ),
                "Accept-Language": "en-IN,en;q=0.9",
            },
        )
        resp.raise_for_status()
        ctype = resp.headers.get("content-type", "").lower()
        if "pdf" in ctype or url.lower().endswith(".pdf"):
            text, _, engine, _ = extract_pdf_bytes(resp.content)
            return text, None, f"pdf ({engine})"
        cleaned, title = extract_clean_html_policy(resp.text)
        return cleaned, title, "html"


def _infer_category_from_text(text: str) -> str:
    low = text.lower()
    for kw, cat in PLAY_CATEGORY_MAP.items():
        if kw in low:
            return cat
    return "General Utility"


async def resolve_play_store_package(package_id: str) -> Optional[dict]:
    """Fetch live Google Play Store listing metadata and linked privacy policy."""
    store_url = f"https://play.google.com/store/apps/details?id={package_id}&hl=en&gl=IN"
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            resp = await client.get(
                store_url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
                    ),
                    "Accept-Language": "en-IN,en;q=0.9",
                },
            )
            if resp.status_code != 200:
                return None
            html = resp.text
    except Exception:
        return None

    soup = BeautifulSoup(html, "html.parser")
    app_title = None
    h1 = soup.find("h1")
    if h1:
        app_title = h1.get_text(strip=True)
    if not app_title and soup.title and soup.title.string:
        app_title = soup.title.string.replace("- Apps on Google Play", "").strip()

    # Locate privacy policy link inside Play Store Data Safety / Developer Contact links
    policy_url = None
    for a in soup.find_all("a", href=True):
        href = a["href"]
        label = a.get_text(" ", strip=True).lower()
        if "privacy" in label or "privacy" in href.lower():
            if href.startswith("http") and "play.google.com" not in href and "policies.google.com" not in href:
                policy_url = href
                break
    if not policy_url:
        # Fallback regex inside Play Store AF_initDataCallback JSON blobs
        m = re.search(r'"(https?://[^"]+privacy[^"]*)"', html, re.IGNORECASE)
        if m and "google.com" not in m.group(1):
            policy_url = m.group(1)

    # Extract developer category hints
    genre_text = ""
    genre_link = soup.find("a", href=re.compile(r"/store/apps/category/"))
    if genre_link:
        genre_text = genre_link.get_text(" ", strip=True)
    inferred_category = _infer_category_from_text(genre_text or (app_title or package_id))

    # Extract developer support email if listed on Play Store page
    dev_email = None
    mailto = soup.find("a", href=re.compile(r"^mailto:", re.IGNORECASE))
    if mailto:
        dev_email = mailto["href"].replace("mailto:", "").split("?")[0].strip()

    # Fetch the actual privacy policy URL if found
    policy_text = ""
    fetch_note = f"Fetched live Google Play listing for {package_id}."
    if policy_url:
        try:
            fetched_text, _, kind = await fetch_url_content(policy_url)
            if len(fetched_text) >= 120:
                policy_text = fetched_text[:18000]
                fetch_note = (
                    f"Fetched live Play Store listing ({app_title or package_id}) and extracted declared "
                    f"privacy policy ({kind}) from {policy_url}."
                )
        except Exception:
            policy_text = ""

    if not policy_text:
        policy_text = (
            f"Live Google Play Package: {package_id}\n"
            f"Application: {app_title or package_id}\n"
            f"Category: {inferred_category}\n"
            f"Privacy Policy URL: {policy_url or 'Not publicly linked in Play HTML'}\n"
            f"Developer Contact: {dev_email or 'Not listed'}\n\n"
            "Note: The remote privacy policy page blocked automated download or requires JavaScript rendering. "
            "Open the Privacy Policy URL in your browser and paste/upload its PDF or text for full clause-level analysis."
        )

    # Sensible baseline permissions for Play Store metadata if manifest is not uploaded
    default_perms = ["POST_NOTIFICATIONS", "ACCESS_COARSE_LOCATION"]
    if inferred_category == "Payments & Finance":
        default_perms = ["CAMERA", "READ_SMS", "READ_CONTACTS", "ACCESS_FINE_LOCATION", "POST_NOTIFICATIONS"]
    elif inferred_category == "Food Delivery & Mobility":
        default_perms = ["ACCESS_FINE_LOCATION", "POST_NOTIFICATIONS", "CAMERA"]
    elif inferred_category == "Messaging & Social":
        default_perms = ["READ_CONTACTS", "CAMERA", "RECORD_AUDIO", "READ_MEDIA_IMAGES", "POST_NOTIFICATIONS"]

    return {
        "app_name": app_title or package_id,
        "app_category": inferred_category,
        "package_id": package_id,
        "policy_url": policy_url,
        "developer_email": dev_email,
        "permissions": default_perms,
        "policy_text": policy_text,
        "source_note": fetch_note,
    }


def extract_package_id_from_url(url: str) -> Optional[str]:
    parsed = urlparse(url)
    if "play.google.com" in parsed.netloc:
        qs = parse_qs(parsed.query)
        if "id" in qs and qs["id"]:
            return qs["id"][0].strip()
    return None


def parse_android_manifest_or_dumpsys(raw_content: str) -> dict:
    """Parse AndroidManifest.xml or adb dumpsys permission text into normalized permissions."""
    found_raw: list[str] = []
    mapped: list[str] = []
    package_name: Optional[str] = None

    # Try XML parsing first
    stripped = raw_content.strip()
    if stripped.startswith("<"):
        try:
            root = ET.fromstring(stripped)
            package_name = root.attrib.get("package")
            for elem in root.iter():
                tag_name = elem.tag.split("}")[-1]
                if tag_name in ("uses-permission", "uses-permission-sdk-23"):
                    for attr_k, attr_v in elem.attrib.items():
                        if attr_k.endswith("name") and attr_v:
                            found_raw.append(attr_v)
        except ET.ParseError:
            pass

    # Regex fallback for partial XML snippets or `adb shell dumpsys package` output
    if not found_raw:
        found_raw = re.findall(r"android\.permission\.([A-Z0-9_]+)", raw_content)
        found_raw = [f"android.permission.{p}" for p in found_raw]

    for perm in found_raw:
        short = perm.split(".")[-1].upper()
        normalized = MANIFEST_PERMISSION_ALIASES.get(short)
        if normalized and normalized in PERMISSION_CATALOG and normalized not in mapped:
            mapped.append(normalized)

    return {
        "package_name": package_name,
        "raw_permissions_found": list(dict.fromkeys(found_raw)),
        "mapped_permissions": mapped,
    }

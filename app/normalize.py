"""Turn whatever a platform script returns into one common product shape."""
import hashlib
import json
import re
from urllib.parse import urlparse


def _first(item, *keys):
    for key in keys:
        value = item.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _number(value):
    """1898, "1898", "₹1,898.00", "58% off" -> float. Anything else -> None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if value >= 0 and value != float("inf") else None
    if isinstance(value, str):
        match = re.search(r"\d[\d,]*(?:\.\d+)?", value)
        if match:
            return float(match.group().replace(",", ""))
    return None


def _url(value):
    """Keep only web links, so a bad value can never become a script link."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if value.startswith("//"):
        value = "https:" + value
    try:
        parsed = urlparse(value)
    except ValueError:
        return None
    return value if parsed.scheme in ("http", "https") and parsed.netloc else None


def _image_url(value):
    url = _url(value)
    # Browsers block or warn on http images inside https pages.
    return re.sub(r"^http://", "https://", url) if url else None


def _images(item):
    raw = _first(item, "images", "product_images", "product_image", "image", "image_url", "thumbnail")
    if isinstance(raw, str):
        raw = [raw]
    elif isinstance(raw, dict):
        # {"1x": url, "2x": url, ...} is one picture in several sizes.
        sizes = sorted(raw.items(), key=lambda kv: abs((_number(kv[0]) or 1) - 2))
        raw = [url for _, url in sizes][:1]
    if not isinstance(raw, list):
        return []
    urls = (_image_url(u.get("url") if isinstance(u, dict) else u) for u in raw)
    return [u for u in urls if u]


def _colors(raw):
    colors = []
    for color in raw if isinstance(raw, list) else []:
        if not isinstance(color, dict):
            continue
        code = str(color.get("color_code") or "").lstrip("#")
        colors.append({
            "name": str(color.get("color_name") or color.get("name") or "Colour"),
            "url": _url(color.get("product_link") or color.get("product_url") or color.get("url")),
            "code": f"#{code}" if re.fullmatch(r"[0-9a-fA-F]{6}|[0-9a-fA-F]{3}", code) else None,
        })
    return colors


def normalize(item, platform_id):
    """Return a clean product dict, or None if the item has no name."""
    if not isinstance(item, dict):
        return None
    name = _first(item, "product_name", "name", "title")
    if not name:
        return None

    url = _url(_first(item, "product_url", "product_link", "url", "link"))
    price = _number(_first(item, "price", "selling_price", "current_price"))
    mrp = _number(_first(item, "mrp", "original_price", "list_price"))
    discount = _number(_first(item, "discount", "discount_percent"))
    if discount is None and price is not None and mrp and mrp > price:
        discount = (mrp - price) / mrp * 100
    offers = _first(item, "offers", "offer")
    if isinstance(offers, str):
        offers = [offers]
    brand = _first(item, "brand")

    return {
        "id": hashlib.sha1(f"{platform_id}|{url}|{name}|{price}".encode()).hexdigest()[:16],
        "platform": platform_id,
        "name": str(name).strip(),
        "url": url,
        "price": price,
        "mrp": mrp,
        "discount": round(discount) if discount is not None and 0 < discount <= 100 else None,
        "images": _images(item),
        "brand": str(brand) if brand else None,
        "offers": [str(o) for o in offers] if isinstance(offers, list) else [],
        "colors": _colors(item.get("colors")),
        "rating": _number(_first(item, "rating", "ratings", "stars")),
        "reviews": _number(_first(item, "reviews", "rating_count", "review_count")),
    }


def normalize_all(raw, platform_id):
    """Accept a list, a JSON string, or {"products"/"results": [...]}."""
    if isinstance(raw, (str, bytes)):
        raw = json.loads(raw)
    if isinstance(raw, dict):
        raw = raw.get("products", raw.get("results"))
    if not isinstance(raw, list):
        raise ValueError("search() must return a list of products")
    products, seen = [], set()
    for item in raw:
        product = normalize(item, platform_id)
        if product and product["id"] not in seen:
            seen.add(product["id"])
            products.append(product)
    return products

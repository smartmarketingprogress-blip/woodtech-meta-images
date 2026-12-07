"""Collect real lifestyle photos per room category for Christmas collage covers.
Writes covers_out/<room>/<id>_<n>.jpg + covers_out/index.json + covers_out/categories.json"""
import io, json, os, re, collections
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image
from generate import FEED_URL, get, parse_feed

ROOMS = {
    "living":  r"σαλ[οό]ν|καναπ|πολυθρ|τραπεζ[αά]κ|έπιπλ[οα] tv|επιπλ[οα] tv|tv",
    "dining":  r"τραπεζαρ|μπουφ|καρ[εέ]κλ(?!α γραφ)",
    "bedroom": r"κρεβ[αά]τ|κομοδ|ντουλ[αά]π|συρταρι|κρεβατοκ",
    "office":  r"γραφε[ίι]|βιβλιοθ",
}
OUT = "covers_out"
PER_ROOM = 40

def white_ratio(im):
    s = im.convert("RGB").resize((60, 60))
    px = list(s.getdata())
    return sum(1 for r, g, b in px if r > 235 and g > 235 and b > 235) / len(px)

def main():
    os.makedirs(OUT, exist_ok=True)
    xml = get(FEED_URL).decode("utf-8", "replace")
    prods = parse_feed(xml)
    cats = collections.Counter(p["category"] for p in prods)
    json.dump(cats.most_common(), open(f"{OUT}/categories.json", "w"), ensure_ascii=False, indent=1)
    index = {}
    for room, rx in ROOMS.items():
        os.makedirs(f"{OUT}/{room}", exist_ok=True)
        cands = [p for p in prods if re.search(rx, (p["category"] or "").lower())
                 and not re.search(r"εξωτ|κ[ήη]π|beach|παραλ|ξαπλ|ομπρ[εέ]λ|horeca|ho\.re\.ca", (p["category"] or "").lower())]
        def check(p):
            for n, u in enumerate(p["images"][:3]):
                u = u.replace("https://wood-tech.gr", "https://www.wood-tech.gr")
                try:
                    r = requests.get(u, timeout=15)
                    im = Image.open(io.BytesIO(r.content)).convert("RGB")
                except Exception:
                    continue
                w, h = im.size
                if min(w, h) < 700 or w / h < 0.9 or w / h > 1.8:
                    continue
                wr = white_ratio(im)
                if wr > 0.12:
                    continue
                fn = f"{room}/{p['id']}_{n}.jpg"
                im.save(f"{OUT}/{fn}", quality=90)
                return {"file": fn, "id": p["id"], "name": p["name"], "price": p["price"],
                        "category": p["category"], "white": round(wr, 3), "size": [w, h]}
            return None
        with ThreadPoolExecutor(16) as ex:
            found = [x for x in ex.map(check, cands[:500]) if x][:PER_ROOM * 2]
        index[room] = {"candidates": len(cands), "photos": found}
        print(room, len(cands), len(found), flush=True)
    json.dump(index, open(f"{OUT}/index.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()

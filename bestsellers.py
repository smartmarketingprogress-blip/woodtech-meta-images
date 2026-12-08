"""Download product photos for the MOF Best Sellers creative (ids from argv/env)."""
import os, re, json, requests, xml.etree.ElementTree as ET
IDS = os.environ.get("IDS", "1148,1150,905,724,904,755,932,903,1007,756,1005,1152").split(",")
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (WoodtechMetaImages)"
root = ET.fromstring(s.get("https://www.wood-tech.gr/skroutz.xml", timeout=120).content)
os.makedirs("bs_out", exist_ok=True)
meta = {}
for p in root.iter("product"):
    pid = (p.findtext("id") or "").strip()
    if pid not in IDS: continue
    urls = [p.findtext("image")] + [e.text for e in p if e.tag.startswith("additional") and e.text]
    files = []
    for i, u in enumerate([u for u in urls if u][:6]):
        r = s.get(u.strip(), timeout=60)
        if r.ok:
            fn = f"{pid}_{i}.jpg"; open(os.path.join("bs_out", fn), "wb").write(r.content); files.append(fn)
    meta[pid] = {"name": p.findtext("name"), "price": p.findtext("price_with_vat"), "link": p.findtext("link"), "files": files}
json.dump(meta, open("bs_out/index.json", "w"), ensure_ascii=False, indent=1)
print(len(meta), "products")

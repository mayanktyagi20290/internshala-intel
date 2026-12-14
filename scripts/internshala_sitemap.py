#!/usr/bin/env python3
"""Reads Internshala sitemaps only (no detail pages, per robots.txt intent) -> data/internshala.json"""
import gzip, json, re, sys, time, datetime
import xml.etree.ElementTree as ET
import requests

SITEMAPS = {"internship": "https://internshala.com/sitemap-internships.xml",
            "job": "https://internshala.com/sitemap-jobs.xml"}
UA = {"User-Agent": "Mozilla/5.0 (compatible; UnstopSEOResearch/1.0)"}
RX = re.compile(r"/(?:internship|job)/detail/(?P<slug>[^/?#]+)$")
SL = re.compile(r"^(?P<role>.+?)-(?:internship|job)s?(?:-in-(?P<city>.+?))?-at-(?P<company>.+?)(?P<id>\d{8,})$")

def title(s): return " ".join(w.capitalize() for w in s.split("-"))

def parse(url, kind, lastmod):
    m = RX.search(url)
    if not m: return None
    slug = m.group("slug"); s = SL.match(slug)
    if not s: return {"url": url, "type": kind, "lastmod": lastmod, "role": title(slug), "city": "", "company": "", "part_time": False, "id": ""}
    role = s.group("role"); pt = role.startswith("part-time-")
    if pt: role = role[len("part-time-"):]
    wfh = role.startswith("work-from-home-")
    if wfh: role = role[len("work-from-home-"):]
    city = title(s.group("city")) if s.group("city") else ("Work From Home" if wfh else "")
    return {"url": url, "type": kind, "lastmod": lastmod, "role": title(role), "city": city,
            "company": title(s.group("company")), "part_time": pt, "id": s.group("id")}

def main():
    rows = []
    for kind, sm in SITEMAPS.items():
        r = requests.get(sm, headers=UA, timeout=120); r.raise_for_status()
        data = gzip.decompress(r.content) if r.content[:2] == b"\x1f\x8b" else r.content
        for el in ET.fromstring(data):
            loc = lm = None
            for c in el:
                t = c.tag.split("}")[-1]
                if t == "loc": loc = (c.text or "").strip()
                elif t == "lastmod": lm = (c.text or "").strip()
            if loc:
                row = parse(loc, kind, lm or "")
                if row: rows.append(row)
        time.sleep(2)
    out = {"generated": datetime.datetime.utcnow().isoformat() + "Z", "count": len(rows), "rows": rows}
    with open("data/internshala.json", "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print("saved", len(rows))

if __name__ == "__main__":
    main()

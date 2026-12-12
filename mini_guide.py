# Mini-guide IPTV Companion : garde 3 jours du guide xmltvfr.fr (titre + court résumé) pour la TV.
import gzip, io, sys, time, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

SOURCES = ["https://xmltvfr.fr/xmltv/xmltv.xml.gz", "https://xmltvfr.fr/xmltv/xmltv.xml"]
OUT = "guide.xml.gz"
DESC_MAX = 200
# Noms en plus pour les chaînes que les fournisseurs écrivent autrement (ex. « CA| ICI RDI »).
ALIASES = {"RDI.ca": ["ICI RDI"]}

def open_source(path=None):
    if path:
        return open(path, "rb")
    for url in SOURCES:
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "IPTV-Companion-mini-guide"}), timeout=300).read()
            return gzip.GzipFile(fileobj=io.BytesIO(data)) if data[:2] == b"\x1f\x8b" else io.BytesIO(data)
        except Exception as error:
            print("Echec", url, error)
    sys.exit("Guide xmltvfr.fr injoignable")

def when(value):
    return datetime.strptime(value[:20].strip(), "%Y%m%d%H%M%S %z")

def main():
    now = datetime.now(timezone.utc)
    start, end = now - timedelta(hours=6), now + timedelta(days=3)
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", compresslevel=9, mtime=0) as gz:
        gz.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<tv source-info-url="https://github.com/racacax/XML-TV-Fr" source-info-name="XML TV Fr">\n')
        kept = 0
        for _, el in ET.iterparse(open_source(sys.argv[1] if len(sys.argv) > 1 else None), events=("end",)):
            if el.tag == "channel":
                ch = ET.Element("channel", id=el.get("id", ""))
                for name in el.findall("display-name"):
                    ET.SubElement(ch, "display-name").text = name.text
                for alias in ALIASES.get(el.get("id", ""), []):
                    ET.SubElement(ch, "display-name").text = alias
                icon = el.find("icon")
                if icon is not None:
                    ET.SubElement(ch, "icon", src=icon.get("src", ""))
                gz.write(ET.tostring(ch, encoding="utf-8") + b"\n")
                el.clear()
            elif el.tag == "programme":
                try:
                    a, b = when(el.get("start")), when(el.get("stop"))
                except Exception:
                    el.clear(); continue
                if b > start and a < end:
                    p = ET.Element("programme", start=el.get("start"), stop=el.get("stop"), channel=el.get("channel", ""))
                    title = el.find("title")
                    ET.SubElement(p, "title").text = title.text if title is not None else ""
                    desc = el.find("desc")
                    if desc is not None and desc.text:
                        text = desc.text.strip()
                        ET.SubElement(p, "desc").text = text if len(text) <= DESC_MAX else text[:DESC_MAX].rsplit(" ", 1)[0] + "…"
                    gz.write(ET.tostring(p, encoding="utf-8") + b"\n")
                    kept += 1
                el.clear()
        gz.write(b"</tv>\n")
    open(OUT, "wb").write(out.getvalue())
    print(f"{OUT} : {kept} emissions, {len(out.getvalue()) / 1e6:.1f} Mo")

main()

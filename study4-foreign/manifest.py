"""Which Wikipedia revisions Study 4 used, and how to get them back.

  python3 manifest.py write   # after the study's own scripts: ja_text/, en_text/, identity.json -> manifest.csv
  python3 manifest.py fetch   # manifest.csv -> ja_text/, en_text/, identity.json (no name search, no identity look-up)

manifest.csv holds facts only (article title, revision id, time, sha256 of the wikitext, identity verdict), no text:
Wikipedia text is CC BY-SA and is not redistributed here. After `fetch`, go on with prepare4.py and analyze4.py.
"""
import csv
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

J = os.path.expanduser("~/claude-scratch/jev/")
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, "manifest.csv")
COLS = ["key_mlbam", "lang", "title", "revid", "timestamp", "cutoff", "sha256", "wikidata", "mlb_id_on_wikidata", "identity", "called"]
UA = {"User-Agent": "jev-baseball research (github.com/yasumorishima/jev-baseball)"}


def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def get(u):
    w = 6
    for _ in range(80):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(max(w, int(e.headers.get("Retry-After") or 0)))
            w = min(w * 1.3, 60)
    raise RuntimeError("429 persisted")


def write():
    ident = json.load(open(J + "foreign/identity.json", encoding="utf-8"))
    called = set(json.load(open(os.path.join(HERE, "results/jev_answers.json"), encoding="utf-8")))
    rows = []
    for lang in ("ja", "en"):
        for f in os.listdir(J + lang + "_text"):
            if not f.endswith(".json"):
                continue
            d = json.load(open(J + lang + "_text/" + f, encoding="utf-8"))
            k = d["key_mlbam"]
            title, qid, ids, verdict = ident[lang][k]
            assert title == d["title"]
            rows.append([int(k), lang, title, d["revid"], d["timestamp"], d["cutoff"], sha(d["text"]), qid or "",
                         " ".join(str(x) for x in ids), verdict, int(k in called)])
    rows.sort(key=lambda r: (r[0], r[1]))
    with open(M, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLS)
        w.writerows(rows)
    print("rows", len(rows), "called players", len({r[0] for r in rows if r[-1]}), "of", len(called))


def fetch():
    rows = list(csv.DictReader(open(M, encoding="utf-8")))
    ident, bad = {"ja": {}, "en": {}}, 0
    os.makedirs(J + "foreign", exist_ok=True)
    for lang in ("ja", "en"):
        os.makedirs(J + lang + "_text", exist_ok=True)
        mine = {}
        for r in rows:
            if r["lang"] == lang:
                mine.setdefault(int(r["revid"]), []).append(r)
        ids = sorted(mine)
        for i in range(0, len(ids), 20):
            left = {"rvcontinue": None}
            while left:
                q = {"format": "json", "action": "query", "prop": "revisions", "rvslots": "main",
                     "rvprop": "ids|timestamp|content", "revids": "|".join(map(str, ids[i:i + 20]))}
                q.update({k: v for k, v in left.items() if v})
                d = get("https://%s.wikipedia.org/w/api.php?%s" % (lang, urllib.parse.urlencode(q)))
                for p in d["query"].get("pages", {}).values():
                    for v in p.get("revisions", []):
                        if "slots" not in v:
                            continue
                        for r in mine.pop(v["revid"], []):
                            t = v["slots"]["main"].get("*")
                            if t is None or sha(t) != r["sha256"]:
                                bad += 1
                                print("DIFFERENT", lang, r["key_mlbam"], r["revid"])
                                continue
                            json.dump(dict(key_mlbam=r["key_mlbam"], title=r["title"], cutoff=r["cutoff"], revid=v["revid"],
                                           timestamp=v["timestamp"], text=t),
                                      open(J + lang + "_text/" + r["key_mlbam"] + ".json", "w", encoding="utf-8"), ensure_ascii=False)
                left = d.get("continue")
            time.sleep(2)
        for v in mine:
            bad += 1
            print("MISSING", lang, v)
        for r in rows:
            if r["lang"] == lang:
                ident[lang][r["key_mlbam"]] = [r["title"], r["wikidata"] or None, r["mlb_id_on_wikidata"].split(), r["identity"]]
    json.dump(ident, open(J + "foreign/identity.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("revisions", len(rows), "not as recorded", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    {"write": write, "fetch": fetch}[sys.argv[1]]()

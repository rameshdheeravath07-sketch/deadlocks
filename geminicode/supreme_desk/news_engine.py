"""
╔══════════════════════════════════════════════════════════╗
║  NEWS ENGINE — RSS + NewsAPI + FinBERT Categorisation    ║
╚══════════════════════════════════════════════════════════╝
"""
import threading, time, logging, hashlib, re
from collections import deque
from datetime import datetime
from typing import Dict, List

logger = logging.getLogger(__name__)

try: import feedparser; FEED_OK=True
except ImportError: FEED_OK=False

try: import requests; REQ_OK=True
except ImportError: REQ_OK=False


_BULL = {"surge","rally","gain","rise","jump","soar","upgrade","beat","bullish","record","profit","dividend","buyback"}
_BEAR = {"crash","fall","drop","plunge","loss","miss","downgrade","bearish","recession","inflation","war","sanction","terror","ban","fine","fraud","penalty"}
_GEO  = {"war","missile","conflict","opec","crude","fomc","treasury","sanctions","geopolitic","russia","ukraine","china"}
_REG  = {"sebi","rbi","tax","gst","budget","regulation","penalty","circular","ban","compliance"}
_CORP = {"q1","q2","q3","q4","earnings","ebitda","merger","ipo","dividend","buyback","result","revenue"}

def _lex(text):
    w = set(re.findall(r"\w+", text.lower()))
    b,be=len(w&_BULL),len(w&_BEAR)
    return (b-be)/(b+be+1e-6)

def _cat(text):
    w=set(re.findall(r"\w+",text.lower()))
    sc={"Geopolitical":len(w&_GEO),"Regulatory":len(w&_REG),"Corporate":len(w&_CORP)}
    best=max(sc,key=sc.get)
    return best if sc[best]>0 else "General"

def _is_mover(score,cat):
    if abs(score)>=0.65: return True
    if cat=="Geopolitical" and abs(score)>=0.4: return True
    return False


class NewsEngine:
    MAX=200; POLL=90

    def __init__(self, feeds:list, finbert, newsapi_key:str=""):
        self.feeds=feeds; self.finbert=finbert; self.newsapi_key=newsapi_key
        self._items: deque = deque(maxlen=self.MAX)
        self._seen: set    = set()
        self._lock         = threading.RLock()
        self.geo_risk: float = 0.0
        # Per-security sentiment score (averaged over matching news)
        self.security_sentiment: Dict[str,float] = {}
        self._running = False

    def start(self):
        self._running=True
        threading.Thread(target=self._loop,daemon=True,name="news-poll").start()
        logger.info("NewsEngine started.")

    def stop(self): self._running=False

    def _loop(self):
        while self._running:
            try: self._fetch()
            except Exception as e: logger.error("News poll: %s",e); self._inject_sim()
            self.geo_risk *= 0.96
            time.sleep(self.POLL)

    def _fetch(self):
        if not FEED_OK: self._inject_sim(); return
        for url in self.feeds:
            try:
                feed = feedparser.parse(url)
                for e in (feed.entries or [])[:8]:
                    self._process(getattr(e,"title",""), getattr(e,"summary",""))
            except: pass
        if self.newsapi_key and REQ_OK:
            self._newsapi()

    def _process(self, title:str, summary:str):
        text = f"{title}. {summary}"
        uid  = hashlib.md5(title.encode()).hexdigest()
        if uid in self._seen or not title.strip(): return
        self._seen.add(uid)
        if len(self._seen)>4000: self._seen=set(list(self._seen)[-2000:])
        score = self.finbert.score(text)
        cat   = _cat(text)
        mover = _is_mover(score, cat)
        item  = {
            "uid":uid,"title":title[:150],"category":cat,
            "sentiment":round(score,3),
            "dir":"[^]" if score>0.1 else ("[v]" if score<-0.1 else "[<>]"),
            "mover":mover,"ts":datetime.now().strftime("%H:%M"),
        }
        with self._lock:
            self._items.appendleft(item)
            if cat=="Geopolitical":
                self.geo_risk = 0.7*self.geo_risk + 0.3*(-score)

    def _newsapi(self):
        try:
            r=requests.get(
                f"https://newsapi.org/v2/top-headlines?country=in&category=business"
                f"&apiKey={self.newsapi_key}&pageSize=15",timeout=5)
            if r.status_code==200:
                for a in r.json().get("articles",[]):
                    self._process(a.get("title",""),a.get("description",""))
        except: pass

    _SIM_HEADLINES = [
        ("RBI holds repo rate; inflation within tolerance band","Regulatory",-0.15),
        ("Nifty50 breaks 23000; FII buying surges to 3-month high","Corporate",0.82),
        ("India-China border standoff escalates; border trade halted","Geopolitical",-0.88),
        ("IT sector Q4 results beat estimates — TCS, INFY outperform","Corporate",0.75),
        ("SEBI tightens F&O participation norms for retail investors","Regulatory",-0.45),
        ("Brent crude spikes 5% on Middle-East supply disruption","Geopolitical",-0.80),
        ("Reliance Industries bags 5G spectrum; stock hits all-time high","Corporate",0.70),
        ("Fed signals one more 25bps hike; dollar strengthens","Geopolitical",-0.55),
        ("Bajaj Finance Q4 NIM expands 40 bps; asset quality stable","Corporate",0.65),
        ("HDFC Bank merger synergies ahead of schedule — management","Corporate",0.60),
    ]

    def _inject_sim(self):
        import random
        for title,cat,score in random.sample(self._SIM_HEADLINES,
                                              min(3,len(self._SIM_HEADLINES))):
            self._process(title, "")

    def items(self, n=50) -> list:
        with self._lock: return list(self._items)[:n]

    def avg_sentiment(self) -> float:
        with self._lock:
            if not self._items: return 0.0
            return float(np.mean([i["sentiment"] for i in list(self._items)[:20]]))

import numpy as np

#!/usr/bin/env python3
"""Offline inspection of public shopping-page network captures.
Does not send network requests, replay sessions, export headers/cookies or
extract account/cart data. Share the generated report, not the original HAR.
"""
import argparse
import base64
import collections
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl

MAX_BODY=8*1024*1024
PRIVATE=re.compile(r"(?:account|customer|checkout|cart|basket|order|payment|token|login|auth|profile|address|session|coupon|card|user)",re.I)
QUERY={"apiVersion","postcode","page","p","limit","offset","category_id","categoryId","fw","pageSize"}
FIELDS={"sku","id","product_id","name","display_name","price","numeric_price","special_price","regular_price","unit_price","reference_price","measure_unit","unit_size","image_url","thumbnail","ean","barcode","store_code","shop_code","postcode","apiVersion","api_version","version","total","total_count","page","page_size","next_page","category_id","categoryId"}

def allowed_url(value,retailer):
    u=urlsplit(value)
    if u.scheme!="https" or u.username or u.password or PRIVATE.search(u.path):
        return None
    if retailer=="hiperdino":
        if u.hostname!="www.hiperdino.es":
            return None
        api=re.fullmatch(r"/rest/c\d+(?:_gt)?/app/V1/(?:config/(?:version|deliveryzone)|catalog/(?:categories|product|search|ean)(?:/[A-Za-z0-9._-]+)*)/?",u.path)
        web=re.fullmatch(r"/c\d+(?:_gt)?/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.html",u.path)
        if not (api or web):
            return None
    elif retailer=="spar-gc":
        if u.hostname not in {"www.spargrancanariaonline.es","api.tisaone.net"}:
            return None
        if not re.search(r"/(?:products?|categor(?:ies|y)|catalog(?:ue)?|stores?|shops?)(?:/|$)",u.path,re.I):
            return None
        if not re.fullmatch(r"/[A-Za-z0-9_./-]+",u.path):
            return None
    else:
        return None
    query={k:v for k,v in parse_qsl(u.query,keep_blank_values=True) if k in QUERY and re.fullmatch(r"[A-Za-z0-9._-]{0,40}",v)}
    return {"host":u.hostname,"path":u.path,"query":query}

def walk(value,depth=0):
    if depth>20:
        return
    if isinstance(value,dict):
        yield value
        for key,child in value.items():
            if not PRIVATE.search(str(key)):
                yield from walk(child,depth+1)
    elif isinstance(value,list):
        for child in value:
            yield from walk(child,depth+1)

def safe_sample(obj):
    out={}
    for k in FIELDS:
        v=obj.get(k)
        if isinstance(v,bool) or v is None:
            continue
        if isinstance(v,(int,float)):
            out[k]=v
        elif isinstance(v,str) and len(v)<=300:
            if k in {"image_url","thumbnail"}:
                u=urlsplit(v)
                if u.scheme=="https" and u.hostname in {"www.hiperdino.es","cdn.hiperdino.es","image.api.tisaone.net"} and not u.query and not u.fragment:
                    out[k]=v
            elif k in {"name","display_name","measure_unit"}:
                out[k]=v
            elif re.fullmatch(r"[A-Za-z0-9., _-]{1,60}",v):
                out[k]=v
    return out

def inspect(har,retailer):
    result=[]
    for entry in har.get("log",{}).get("entries",[]):
        req=entry.get("request",{})
        res=entry.get("response",{})
        if req.get("method")!="GET":
            continue
        route=allowed_url(req.get("url",""),retailer)
        if not route:
            continue
        item={**route,"status":res.get("status"),"mime":str(res.get("content",{}).get("mimeType","")).split(";")[0]}
        if item["status"]==200 and "json" in item["mime"].lower():
            body=res.get("content",{}).get("text","")
            if isinstance(body,str) and len(body)<=MAX_BODY*2:
                try:
                    if res["content"].get("encoding")=="base64":
                        body=base64.b64decode(body,validate=True)
                    if len(body)<=MAX_BODY:
                        value=json.loads(body)
                        objects=list(walk(value))
                        fields=collections.Counter(k for obj in objects for k in obj if k in FIELDS)
                        samples=[safe_sample(o) for o in objects if ({"sku","product_id","id"} & o.keys()) and ({"price","numeric_price","unit_price","special_price"} & o.keys())]
                        area=[safe_sample(o) for o in objects if {"postcode","store_code","shop_code","apiVersion","api_version"} & o.keys()]
                        item.update(fields=dict(fields),products_detected=len(samples),sample_products=samples[:3],area_candidates=area[:3])
                except (ValueError,TypeError,UnicodeError):
                    item["note"]="Response not parseable as JSON"
        result.append(item)
    return {"retailer":retailer,"routes":result,"note":"Only allowlisted GET routes and selected public catalogue fields. No headers, cookies or raw response bodies."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("har",type=Path)
    p.add_argument("--retailer",choices=["hiperdino","spar-gc"],default="hiperdino")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.har.stat().st_size>100*1024*1024:
        p.error("HAR exceeds 100 MB")
    report=inspect(json.loads(a.har.read_text(encoding="utf-8-sig")),a.retailer)
    a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"{len(report['routes'])} public routes found. Share only the report after reviewing it.")
if __name__=="__main__":
    main()

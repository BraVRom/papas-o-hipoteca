#!/usr/bin/env python3
"""HiperDino public catalogue pilot. No authentication, redirects or retries.
Capture only when automated access and intended reuse are permitted.
The API schema has been observed across 143 intermediate categories.
A complete traversal does not guarantee every possible product or availability.
"""
import argparse
import datetime as dt
import json
import re
import time
import urllib.request
from urllib.error import HTTPError, URLError
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

BASE="https://www.hiperdino.es/rest/c9504/app/V1/catalog/"
POSTCODE="35010"
ZONE="c9504"
MAX_REQUESTS=150
MAX_BODY=20*1024*1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url,code,"Unexpected redirect",headers,fp)

def request(category_id=None):
    if category_id is not None and not re.fullmatch(r"[0-9]{1,8}",str(category_id)):
        raise ValueError("Invalid category identifier")
    url=BASE+"categories"+("/"+str(category_id) if category_id is not None else "")+"?apiVersion="
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"PapasOHipoteca/0.4 (catalogue pilot)"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=60) as res:
        if res.headers.get_content_type()!="application/json":
            raise ValueError("Unexpected content type")
        raw=res.read(MAX_BODY+1)
        if len(raw)>MAX_BODY:
            raise ValueError("Oversized response")
        return json.loads(raw)

def category_tree(data):
    nodes={}
    def walk(node,parents=()):
        key=str(node["category_id"])
        if not re.fullmatch(r"[0-9]{1,8}",key) or key in nodes:
            raise ValueError("Invalid or duplicate category")
        path=(*parents,node["name"].strip())
        children=node["children"]
        if not path[-1] or not isinstance(children,list) or len(path)>10:
            raise ValueError("Invalid tree")
        nodes[key]={"path":path,"leaf":not children}
        for c in children:
            walk(c,path)
    for root in data["categories"]:
        walk(root)
    if not nodes or len(nodes)>2000:
        raise ValueError("Unexpected category tree")
    return nodes

def money(value):
    d=Decimal(str(value).replace("€","").replace("\xa0","").replace(" ","").replace(",","."))
    if not d.is_finite() or not 0<d<=10000 or d!=d.quantize(Decimal("0.01")):
        raise ValueError("Invalid money")
    return d

def format_name(name):
    m=re.search(r"(?:(\d+)\s*x\s*)?(\d+(?:[.,]\d+)?)\s*(ml|cl|l|kg|g)\s*$",name,re.I)
    if not m:
        return None,None,None,None
    n=int(m[1] or 1)
    if n<1:
        return None,None,None,None
    unit=m[3].lower()
    qty=Decimal(m[2].replace(",","."))*n*{"ml":Decimal(".001"),"cl":Decimal(".01"),"l":Decimal(1),"kg":Decimal(1),"g":Decimal(".001")}[unit]
    return m[0],qty,"l" if unit in ("ml","cl","l") else "kg",n

def normalize(data,category_id,path,date,nodes=None):
    if set(data)!={"products"} or not isinstance(data["products"],list):
        raise ValueError("Unverified response or pagination contract")
    rows=[]
    for p in data["products"]:
        sku=p["sku"]
        if not re.fullmatch(r"[0-9]{18}",sku) or not re.fullmatch(r"[0-9]+",str(p["product_id"])):
            raise ValueError("Unexpected SKU or product ID")
        if p.get("code") is not None:
            raise ValueError("Product error response")
        price=money(p["numeric_price"])
        regular=money(p["price"])
        special=money(p["special_price"])
        if price!=special:
            raise ValueError("Effective price inconsistent")
        product_category=str(p["category_id"])
        actual_path=path
        if nodes is not None:
            if product_category not in nodes:
                raise ValueError("Unknown product category")
            actual_path=nodes[product_category]["path"]
            # Promotional collections may reference SKUs from regular taxonomy.
            promotional = {"Ofertas folleto","Navidad","La Recesta","Especial AirFryer","Viral en redes","Marca propia"}
            if tuple(actual_path[:len(path)])!=tuple(path) and path[0] not in promotional:
                raise ValueError("Product outside requested category")
        name=p["name"].strip()
        if not name or len(name)>350:
            raise ValueError("Invalid product name")
        fmt,qty,unit,n=format_name(name)
        by_unit=p.get("measure_unit")=="UN" and p.get("has_options") is False
        image=None
        if p.get("main_image"):
            u=urlsplit(p["main_image"])
            if u.scheme=="https" and u.hostname in {"www.hiperdino.es","cdn.hiperdino.es"} and not u.username and not u.password:
                image=p["main_image"]
        rows.append({"retailer":"hiperdino","channel":"online","postcode":POSTCODE,"zone_id":ZONE,"island":"Gran Canaria",
          "date":date,"sku":sku,"sku_kind":"retailer_sku","product_id":str(p["product_id"]),"category_id":str(p["category_id"]),
          "name":name,"category":list(actual_path),"price_eur":str(price.quantize(Decimal(".01"))),
          "previous_price_eur":str(regular.quantize(Decimal(".01"))) if regular>price else None,
          "display_format":fmt,"unit_size":str(qty) if qty else None,"size_format":unit,
          "reference_price_eur":str((price/qty).quantize(Decimal(".001"))) if qty and by_unit else None,
          "reference_format":unit if qty and by_unit else None,"reference_price_origin":"calculated_from_display_name" if qty and by_unit else None,
          "is_pack":bool(n and n>1),"total_units":n,"approx_size":not by_unit,"selling_method":0 if by_unit else None,
          "measure_unit":p.get("measure_unit"),"availability_verified":False,"status":None,
          "barcode":None,"comparison_ready":False,"source_url":BASE+"categories/"+str(category_id)+"?apiVersion=",
          "image_sku":p.get("image_sku"),"images_count":p.get("images_count"),"image_url":image,
          "multibuy_label":p.get("promotion") or None,"promotion_description":(p.get("promotion_description") or "").strip() or None})
    return rows

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)


def capture(ids,call=request,pause=time.sleep,checkpoint=None):
    nodes=category_tree(call())
    all_requested=ids is None
    if all_requested:
        ids=[k for k,n in nodes.items() if len(n["path"])==2 or (len(n["path"])==1 and n["leaf"])]
    if not 1<=len(ids)<MAX_REQUESTS or len(set(ids))!=len(ids):
        raise ValueError("Unexpected request count")
    rows={}
    date=dt.datetime.now(dt.timezone.utc).date().isoformat()
    counts={}
    if checkpoint is not None:
        checkpoint=Path(checkpoint)
        meta=checkpoint/"capture.json"
        expected={"date":date,"zone":ZONE,"ids":ids,"schema":1}
        if meta.exists():
            if json.loads(meta.read_text(encoding="utf-8"))!=expected:
                raise ValueError("Checkpoint belongs to another date or category set; use a new output filename")
        else:
            write_json(meta,expected)
    for key in ids:
        if key not in nodes:
            raise ValueError("Unknown category")
        saved=checkpoint/(key+".json") if checkpoint is not None else None
        if saved is not None and saved.exists():
            cached=json.loads(saved.read_text(encoding="utf-8"))
            if cached.get("date")!=date or cached.get("category")!=key:
                raise ValueError("Invalid checkpoint")
            items=cached["rows"]
            if not isinstance(items,list) or any(not isinstance(r,dict) or r.get("date")!=date or r.get("zone_id")!=ZONE or r.get("retailer")!="hiperdino" or not re.fullmatch(r"[0-9]{18}",str(r.get("sku",""))) for r in items):
                raise ValueError("Invalid checkpoint rows")
        else:
            pause(3)
            response=call(key)
            items=normalize(response,key,nodes[key]["path"],date,nodes)
            if saved is not None:
                # Store only validated normalized catalogue fields, never session data.
                write_json(saved,{"date":date,"category":key,"rows":items})
        counts[key]=len(items)
        for row in items:
            old=rows.get(row["sku"])
            if old and any(old[k]!=row[k] for k in ("price_eur","name","measure_unit")):
                raise ValueError("Conflicting SKU")
            # Prefer ordinary taxonomy over promotional cross-listings.
            promotional={"Ofertas folleto","Navidad","La Recesta","Especial AirFryer","Viral en redes","Marca propia"}
            if old is None:
                rows[row["sku"]]=row
            elif old["category"][0] in promotional and row["category"][0] not in promotional:
                for field in ("multibuy_label","promotion_description"):
                    if not row.get(field) and old.get(field):
                        row[field]=old[field]
                rows[row["sku"]]=row
        print(f"Category {key}: {len(items)} products; {len(rows)} unique",flush=True)
    if not rows:
        raise ValueError("No products")
    return {"schema":1,"source":"HiperDino public category API","source_url":BASE+"categories?apiVersion=",
            "postcode":POSTCODE,"zone_id":ZONE,"captured_on":date,"scope":"Selected categories; completeness not established",
            "complete_catalogue":False,"publication_permission_verified":False,
            "report":{"unique_products":len(rows),"category_counts":counts,"tree_nodes":len(nodes),"all_intermediate_requested":all_requested,"leaf_categories_observed":len({r["category_id"] for r in rows.values()}),"leaf_categories_in_tree":sum(n["leaf"] for n in nodes.values())},
            "observations":list(rows.values())}

PACKED_COLUMNS=("sku","product_id","category_id","source_category_id","name","price_eur","previous_price_eur",
                "display_format","unit_size","size_format","reference_price_eur","is_pack","total_units",
                "approx_size","selling_method","measure_unit","image_sku","images_count","multibuy_label","promotion_description")

def pack_snapshot(payload):
    rows=payload["observations"]
    if len(rows)!=len({r["sku"] for r in rows}):
        raise ValueError("Duplicate SKU")
    records=[]
    paths={}
    for r in rows:
        key=r["category_id"]
        if key in paths and paths[key]!=r["category"]:
            raise ValueError("Inconsistent category path")
        paths[key]=r["category"]
        route=re.fullmatch(re.escape(BASE)+r"categories/(\d+)\?apiVersion=",r["source_url"])
        if not route:
            raise ValueError("Unexpected product source")
        record={**r,"source_category_id":route[1],
                "image_sku":None if r["image_sku"]==r["sku"] else r["image_sku"]}
        records.append([record.get(k) for k in PACKED_COLUMNS])
    return {**{k:v for k,v in payload.items() if k!="observations"},
            "schema":2,"encoding":"hiperdino-columns-v1","columns":list(PACKED_COLUMNS),
            "category_paths":paths,"records":records,
            "image_link_template":"https://cdn.hiperdino.es/catalog/product/200x200/{image_sku}_1.jpg",
            "image_attribution":"HiperDino; original CDN links; individual availability not verified.",
            "report":{**payload["report"],
                      "images_with_identifier":sum(bool(re.fullmatch(r"[0-9]{18}",str(r.get("image_sku","")))) and str(r.get("images_count","")).isdigit() and int(r["images_count"])>0 for r in rows),
                      "direct_discounts":sum(bool(r.get("previous_price_eur")) for r in rows),
                      "multibuy_promotions":sum(bool(r.get("promotion_description")) for r in rows)}}

def validate_public_snapshot(result,prior=None):
    report=result["report"]
    counts=report["category_counts"]
    if not report["all_intermediate_requested"] or len(counts)<120 or report["unique_products"]<10000:
        raise ValueError("Unexpected catalogue coverage; previous snapshot preserved")
    if report["leaf_categories_observed"]<600:
        raise ValueError("Unexpected leaf category coverage")
    if prior:
        old=prior["report"]
        if report["unique_products"]<0.8*old["unique_products"] or len(counts)<0.9*len(old["category_counts"]):
            raise ValueError("Unexpected drop in catalogue coverage")
    return pack_snapshot(result)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--authorized-access",action="store_true")
    p.add_argument("--scheduled-public-snapshot",action="store_true",help="Operator-approved public snapshot; no retailer permission asserted")
    p.add_argument("--category",action="append",default=[])
    p.add_argument("--all",action="store_true",help="Request each intermediate category once; coverage remains subject to validation")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if not (a.authorized_access or a.scheduled_public_snapshot):
        p.error("Explicit operator approval required")
    if a.scheduled_public_snapshot and (not a.all or a.category):
        p.error("Scheduled mode requires --all")
    try:
        if a.all and a.category:
            p.error("Choose --all or explicit categories")
        result=capture(None if a.all else a.category or ["239"],checkpoint=None if a.scheduled_public_snapshot else a.out.with_suffix(a.out.suffix+".checkpoint"))
        if a.scheduled_public_snapshot:
            prior=json.loads(a.out.read_text(encoding="utf-8")) if a.out.exists() else None
            result=validate_public_snapshot(result,prior)
    except HTTPError as e:
        print(f"Stopped: HTTP {e.code}; previous output untouched")
        raise SystemExit(73 if e.code in (401,403,429,451) else 1) from None
    except (URLError,ValueError,TypeError,KeyError,InvalidOperation,OSError) as e:
        raise SystemExit(f"Stopped: {e}; existing output untouched. Validated categories retained in checkpoint.") from None
    write_json(a.out,result)
    print(f"Saved {result['report']['unique_products']} products to {a.out}",flush=True)
if __name__=="__main__":
    main()

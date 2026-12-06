import json,urllib.request,urllib.error,concurrent.futures,hashlib
# Exact IDs identified in the uploaded map. No source file or asset bytes published.
assets=[("sidewalk mesh",12785991737),("window mesh",10997759871),("pot mesh",11268992650),("road mesh",12638144559),("sidewalk color",6303815290),("sidewalk normal",6303814824),("road color",6317467604)]
def probe(item):
    name,aid=item
    result={"name":name,"id":aid}
    # Legacy public endpoint and documented official endpoint. No authentication bypass.
    for label,url in [("assetdelivery",f"https://assetdelivery.roblox.com/v1/asset/?id={aid}"),("open_cloud",f"https://apis.roblox.com/asset-delivery-api/v1/assetId/{aid}")]:
        rec={}
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"ModernCity-Asset-Preflight/1.0"})
            with urllib.request.urlopen(req,timeout=25) as r:
                data=r.read(65536)
                rec={"http":r.status,"content_type":r.headers.get("Content-Type"),"sample_bytes":len(data),"mesh_header":data.startswith(b"version "),"png_header":data.startswith(b"\\x89PNG"),"jpeg_header":data[:2].hex()=="ffd8"}
                if "json" in (rec["content_type"] or ""):
                    rec["response_kind"]="JSON_METADATA_NOT_MESH"
        except urllib.error.HTTPError as e:rec={"http":e.code}
        except Exception as e:rec={"error":type(e).__name__}
        result[label]=rec
    return result
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(probe,assets))
open("modern-city-access-report.json","w").write(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))

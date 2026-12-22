"""DoboX 庄原市 町丁目（EPSG:6671）を、緯度経度に変換・簡略化して GEOmap 用の JS にする"""
import json, sys, zipfile
from pyproj import Transformer
from shapely.geometry import shape, mapping
from shapely.ops import transform

src, out = sys.argv[1], sys.argv[2]
z = zipfile.ZipFile(src)
name = [n for n in z.namelist() if n.endswith(".geojson")][0]
gj = json.loads(z.read(name).decode("utf-8-sig"))
tf = Transformer.from_crs(6671, 4326, always_xy=True).transform

def rnd(o):
    if isinstance(o, (list, tuple)):
        if o and isinstance(o[0], (int, float)):
            return [round(o[0], 6), round(o[1], 6)]
        return [rnd(x) for x in o]
    return o

feats, before, after = [], 0, 0
for f in gj["features"]:
    p = f["properties"]
    g = shape(f["geometry"])
    before += sum(len(r.coords) for poly in getattr(g, "geoms", [g]) for r in [poly.exterior, *poly.interiors])
    g = g.simplify(5, preserve_topology=True)          # 5m 未満の細かい凹凸を間引く
    after += sum(len(r.coords) for poly in getattr(g, "geoms", [g]) for r in [poly.exterior, *poly.interiors])
    g = transform(tf, g)
    m = mapping(g)
    n = (p.get("TOWN_NAME1") or "") + ((" " + p["TOWN_NAME2"]) if p.get("TOWN_NAME2") else "")
    feats.append({"n": n, "t": m["type"], "c": rnd(m["coordinates"])})

data = {"source": "広島県 DoboX「都市計画区域情報_性別年齢別人口_庄原市_2020」町丁目単位（CC BY 4.0）を加工", "features": feats}
with open(out, "w", encoding="utf-8") as fp:
    fp.write("// 庄原市の町丁目の区域（町名の自動取得に使う）。自動生成ファイル\n")
    fp.write("window.SHOBARA_TOWNS = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(len(feats), "区域", "点の数", before, "->", after)

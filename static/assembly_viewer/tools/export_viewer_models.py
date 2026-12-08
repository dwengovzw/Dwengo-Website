"""Export positioned part meshes from SolidWorks assembly STEP files for the assembly viewer.

Usage: python export_viewer_models.py <assembly.STEP> <out_dir> [--merge name1,name2] [--replace old=new.STEP,...]
Writes <out_dir>/*.glb (one per unique geometry, mm units) and <out_dir>/instances.json.
"""
import json, re, struct, sys
from pathlib import Path
import numpy as np
import cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label, TDF_Tool
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:60]


def write_glb(path, verts, tris):
    verts = np.asarray(verts, dtype=np.float32)
    tris = np.asarray(tris, dtype=np.uint32).reshape(-1)
    vb, ib = verts.tobytes(), tris.tobytes()
    pad = lambda b, c=b"\x00": b + c * ((4 - len(b) % 4) % 4)
    vb = pad(vb); binary = vb + pad(ib)
    gltf = {
        "asset": {"version": "2.0", "generator": "gripit export_viewer_models.py"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": verts.nbytes, "target": 34962},
            {"buffer": 0, "byteOffset": len(vb), "byteLength": tris.nbytes, "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(verts), "type": "VEC3",
             "min": verts.min(0).tolist(), "max": verts.max(0).tolist()},
            {"bufferView": 1, "componentType": 5125, "count": len(tris), "type": "SCALAR"},
        ],
    }
    js = pad(json.dumps(gltf, separators=(",", ":")).encode(), b" ")
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binary))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(binary), 0x004E4942) + binary
    Path(path).write_bytes(out)


def tess(shape, tol):
    v, t = cq.Shape.cast(shape).tessellate(tol, 0.35)
    return [(p.x, p.y, p.z) for p in v], t


def trsf_to_list(loc):
    tr = loc.Transformation()
    m = [[tr.Value(r, c) for c in range(1, 5)] for r in range(1, 4)] + [[0, 0, 0, 1]]
    return [m[r][c] for c in range(4) for r in range(4)]  # column-major for three.js


def main():
    asm, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    merge, replace = set(), {}
    for a in sys.argv[3:]:
        if a.startswith("--merge="):
            merge = set(a.split("=", 1)[1].split(","))
        if a.startswith("--replace="):
            for kv in a.split("=", 1)[1].split(";"):
                k, v = kv.split("=>")
                replace[k] = [str(Path(p).resolve()) for p in v.split("|")]
    out.mkdir(parents=True, exist_ok=True)
    import os
    os.chdir(asm.parent)  # external part references in the STEP are relative
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    r = STEPCAFControl_Reader(); r.SetNameMode(True)
    r.ReadFile(asm.name); r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def name(l):
        n = TDataStd_Name()
        return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), n) else "?"

    def entry(l):
        s = TCollection_AsciiString(); TDF_Tool.Entry_s(l, s); return s.ToCString()

    instances, geoms, bounds = [], {}, {}
    counter = {}

    def add_geom(key, shape, tol=0.04):
        if key in geoms:
            return geoms[key]
        v, t = tess(shape, tol)
        if not v:
            print("  EMPTY geometry:", key, flush=True)
            geoms[key] = None
            return None
        fn = f"{slug(key)}.glb"
        write_glb(out / fn, v, t)
        a = np.array(v); bounds[fn] = (a.min(0), a.max(0))
        geoms[key] = fn
        print("  geom", fn, len(v), "verts", flush=True)
        return fn

    def walk(label, loc, path):
        ref = label
        if st.IsReference_s(label):
            ref = TDF_Label(); st.GetReferredShape_s(label, ref)
            loc = loc.Multiplied(st.GetLocation_s(label))
        nm = name(ref)
        subs = TDF_LabelSequence(); st.GetComponents_s(ref, subs)
        is_leaf = subs.Length() == 0 or any(m in nm for m in merge)
        if not is_leaf:
            for i in range(1, subs.Length() + 1):
                walk(subs.Value(i), loc, path + [nm])
            return
        counter[nm] = counter.get(nm, 0) + 1
        inst_id = f"{slug(nm)}-{counter[nm]}"
        if nm in replace:
            for k, repl in enumerate(replace[nm]):
                shape = cq.importers.importStep(repl).val().wrapped
                g = add_geom(Path(repl).stem, shape)
                instances.append({"id": f"{slug(Path(repl).stem)}-{counter[nm]}", "name": Path(repl).stem,
                                  "geom": g, "matrix": trsf_to_list(loc), "replaced": nm})
            return
        shape = st.GetShape_s(ref)
        g = add_geom(nm, shape)
        if g is None:
            return
        instances.append({"id": inst_id, "name": nm, "geom": g, "matrix": trsf_to_list(loc)})

    roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
    walk(roots.Value(1), TopLoc_Location(), [])

    for inst in instances:
        m = np.array(inst["matrix"]).reshape(4, 4).T
        lo, hi = bounds[inst["geom"]]
        corners = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        g = (m @ corners.T).T[:, :3]
        inst["center"] = [round(float(c), 1) for c in g.mean(0)]
        inst["size"] = [round(float(c), 1) for c in g.max(0) - g.min(0)]
    (out / "instances.json").write_text(json.dumps(instances, indent=1), encoding="utf-8")
    print("instances", len(instances), "geoms", len(geoms))


if __name__ == "__main__":
    main()

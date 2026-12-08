"""Render consistent part images (PNG) for the Grip-IT fiche tables.

Usage (from the assembly_viewer folder):
    python tools/render_parts.py <out_dir>

Printed parts, servo and sensor come from the viewer meshes (models/*/ *.glb) or the Kit_v1.1 STLs.
Standard hardware (bolts, shoulder bolts, locknuts) is generated procedurally with the correct
dimensions, because the CAD assemblies only contain M4 stand-ins.
"""
import json, os, struct, sys
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

HERE = Path(__file__).resolve().parent.parent          # assembly_viewer
# Kit_v1.1 lives in the VLAIO25 project folder, not in the website repository.
KIT = Path(os.environ.get("GRIPIT_KIT", r"C:\Users\tomne\Documents\work\projecten\VLAIO25\Kit_v1.1"))
LNK, ROT = HERE / "models/linkage", HERE / "models/rotational"

COL = {  # same palette as app.js = print colours of the kit
    "green": (0x3f, 0xa3, 0x4d), "purple": (0x6a, 0x4f, 0xe0), "pink": (0xf0, 0x60, 0x7f),
    "orange": (0xf7, 0x93, 0x1e), "maroon": (0x9d, 0x22, 0x35), "tpu": (0x2a, 0x2a, 0x2a),
    "metal": (0x9a, 0xa3, 0xab), "insert": (0xc9, 0xa6, 0x46), "servo": (0x1f, 0x4f, 0xe0),
    "pcb": (0x7f, 0xc4, 0xa0), "nylon": (0xf2, 0xf0, 0xe8),
}


# ---------- mesh sources ----------
def glb(path):
    b = Path(path).read_bytes()
    jlen = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + jlen])
    bin0 = 20 + jlen + 8
    def acc(i, dt, n):
        a = j["accessors"][i]; bv = j["bufferViews"][a["bufferView"]]
        off = bin0 + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(b, dt, a["count"] * n, off)
    return acc(0, np.float32, 3).reshape(-1, 3).astype(float), acc(1, np.uint32, 1).reshape(-1, 3)


def stl(path):
    r = vtk.vtkSTLReader(); r.SetFileName(str(path)); r.Update()
    pd = r.GetOutput()
    from vtk.util.numpy_support import vtk_to_numpy
    v = vtk_to_numpy(pd.GetPoints().GetData()).astype(float)
    c = vtk_to_numpy(pd.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    return v, c


def cq_mesh(shape, tol=0.02):
    vs, ts = shape.tessellate(tol, 0.2)
    return np.array([(p.x, p.y, p.z) for p in vs]), np.array(ts)


def placed(models, iid):
    inst = {i["id"]: i for i in json.load(open(models / "instances.json"))}[iid]
    v, t = glb(models / inst["geom"])
    m = np.array(inst["matrix"]).reshape(4, 4).T
    return (np.c_[v, np.ones(len(v))] @ m.T)[:, :3], t


# ---------- procedural hardware ----------
import cadquery as cq

SHCS = {2: (3.8, 2, 1.5), 2.5: (4.5, 2.5, 2), 3: (5.5, 3, 2.5), 5: (8.5, 5, 4)}  # ISO 4762: dk, k, s


def socket_screw(d, length):
    dk, k, s = SHCS[d]
    head = (cq.Workplane("XY").circle(dk / 2).extrude(k).faces(">Z").edges().fillet(k * 0.12)
            .faces(">Z").workplane().polygon(6, s / np.cos(np.pi / 6)).cutBlind(-k * 0.6))
    shaft = cq.Workplane("XY").circle(d / 2).extrude(-length).faces("<Z").chamfer(d * 0.12)
    return head.union(shaft).val()


def shoulder_bolt(length, shoulder=4, thread=3, thread_len=4, dk=7, k=3):
    head = (cq.Workplane("XY").circle(dk / 2).extrude(k).faces(">Z").edges().fillet(0.4)
            .faces(">Z").workplane().polygon(6, 2 / np.cos(np.pi / 6)).cutBlind(-k * 0.6))
    sh = cq.Workplane("XY").circle(shoulder / 2).extrude(-length)
    th = (cq.Workplane("XY").workplane(offset=-length).circle(thread / 2).extrude(-thread_len)
          .faces("<Z").chamfer(0.3))
    return head.union(sh).union(th).val()


def locknut(d=3, s=5.5, h=4.0, metal_h=2.6):
    nut = (cq.Workplane("XY").polygon(6, s / np.cos(np.pi / 6)).extrude(metal_h)
           .edges(">Z or <Z").chamfer(0.3).faces(">Z").workplane().hole(d))
    nylon_ring = (cq.Workplane("XY").workplane(offset=metal_h).circle(s * 0.38).circle(d / 2 * 1.05)
                  .extrude(h - metal_h - 0.15))
    cap = (cq.Workplane("XY").workplane(offset=metal_h).polygon(6, s / np.cos(np.pi / 6))
           .extrude(h - metal_h).edges(">Z").chamfer(0.5)
           .faces(">Z").workplane().hole(s * 0.76))
    return nut.union(cap).val(), nylon_ring.val()


# ---------- rendering ----------
def actor(v, t, cat):
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.ascontiguousarray(v), deep=True))
    cells = vtk.vtkCellArray()
    off = np.arange(0, 3 * len(t) + 1, 3, dtype=np.int64)
    cells.SetData(numpy_to_vtkIdTypeArray(off, deep=True),
                  numpy_to_vtkIdTypeArray(np.ascontiguousarray(t, dtype=np.int64).ravel(), deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(35); n.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    p = a.GetProperty(); p.SetColor(*[c / 255 for c in COL[cat]])
    metal = cat in ("metal", "insert")
    p.SetAmbient(0.25); p.SetDiffuse(0.75 if not metal else 0.6)
    p.SetSpecular(0.6 if metal else 0.15); p.SetSpecularPower(40 if metal else 15)
    return a


def render(meshes, out, view=(1, -1, 0.9), up=(0, 0, 1), size=480):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for v, t, cat in meshes:
        ren.AddActor(actor(v, t, cat))
    allv = np.vstack([m[0] for m in meshes])
    c = (allv.min(0) + allv.max(0)) / 2
    r = np.linalg.norm(allv.max(0) - allv.min(0)) / 2
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(*c)
    d = np.array(view, float); d /= np.linalg.norm(d)
    cam.SetPosition(*(c + d * r * 5)); cam.SetViewUp(*up)
    cam.SetViewAngle(20)
    ren.ResetCamera(); cam.Zoom(0.95)
    ren.RemoveAllLights()
    for pos, inten in (((1, -1, 2), 0.75), ((-1.5, 1, 0.5), 0.35), ((0, -2, -1), 0.2)):
        lt = vtk.vtkLight(); lt.SetLightTypeToCameraLight(); lt.SetPosition(*pos); lt.SetIntensity(inten)
        ren.AddLight(lt)
    hl = vtk.vtkLight(); hl.SetLightTypeToHeadlight(); hl.SetIntensity(0.35); ren.AddLight(hl)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(size, size)
    rw.SetMultiSamples(8); rw.AddRenderer(ren); rw.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(rw); w2i.ReadFrontBufferOff(); w2i.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(str(out)); wr.SetInputConnection(w2i.GetOutputPort()); wr.Write()
    rw.Finalize()


def g(models, name, cat):
    v, t = glb(models / f"{name}.glb"); return [(v, t, cat)]


def s(rel, cat):
    v, t = stl(KIT / rel); return [(v, t, cat)]


def hw(shape, cat="metal"):
    v, t = cq_mesh(shape); return [(v, t, cat)]


def sensor_module(explode=0.0):
    parts = [("finger_sensor_board_step-1", "pcb"), ("sensor_sleeve_v4-1", "maroon"),
             ("sensor_sleeve_v4_tpu_cover-1", "tpu")]
    ms = [(*placed(LNK, i), c) for i, c in parts]
    if explode:
        c_sleeve = ms[1][0].mean(0); c_cover = ms[2][0].mean(0)
        d = c_cover - c_sleeve; d /= np.linalg.norm(d)
        ms[0] = (ms[0][0] - d * explode, ms[0][1], ms[0][2])
        ms[2] = (ms[2][0] + d * explode, ms[2][1], ms[2][2])
    return ms


def jobs():
    nut, ring = locknut()
    return {
        "connectieplaat": (g(LNK, "bayonet_screw_connector_with_set_screw_gripper_connection", "green"), {}),
        "vingerbasis": (g(LNK, "base_v5", "green"), {}),
        "servo_mg90s": (g(LNK, "servo", "servo"), {}),
        "tandwiel_d10": (g(LNK, "spur_gear_iso_iso_spur_gear_1m_10t_20pa_5fw_s10a75h50l4_0n", "purple"), {}),
        "stang_met_tandwiel": (g(LNK, "geared_arm_iso_spur_gear_1m_16t_20pa_3fw_s16a75h50l3_0n", "purple"), {}),
        "stang_zonder_tandwiel": (g(LNK, "non_geared_link", "purple"), {}),
        "stang_vingerverbinding": (g(LNK, "finger_link_v3", "purple"), {}),
        "zwaluwstaartverbinding": (g(LNK, "finger_v1_dovetail_connector", "orange"), {}),
        "vingertop": (g(LNK, "finger_extension_v3", "orange"), {}),
        "sensormodule": (sensor_module(), {}),
        "sensormodule_explosie": (sensor_module(explode=9), {}),
        "sensorbehuizing_v4": (g(LNK, "sensor_sleeve_v4", "maroon"), {}),
        "tpu_kapje": (g(LNK, "sensor_sleeve_v4_tpu_cover", "tpu"), {}),
        "rotatiearm_lang": (g(ROT, "ridgid_rotational_geared_arm_v2", "pink"), {}),
        "rotatiearm_kort": (s("04_rotatiegrijper/STL/rotational_geared_arm_blank_for_building2.stl", "pink"), {}),
        "rotatiearm_kort_versprongen": (s("04_rotatiegrijper/STL/rotational_geared_arm_blank_for_building1.stl", "pink"), {}),
        "klein_tandwiel": (g(ROT, "spur_gear_iso_iso_spur_gear_1m_14t_20pa_5fw_s14a75h50l4_0n", "pink"), {}),
        "groot_tandwiel": (g(ROT, "spur_gear_large_d25_m1_z25_iso_spur_gear_1m_25t_20pa_3fw_s25", "pink"), {}),
        "afstandhouder": (g(ROT, "spacer_for_large_spur_gear", "pink"), {}),
        "m5_inzetstuk": (g(LNK, "ruthex_rx_m5x9_5_step", "insert"), {}),
        "m2x6_inbusbout": (hw(socket_screw(2, 6)), {}),
        "m2_5x6_inbusbout": (hw(socket_screw(2.5, 6)), {}),
        "m3x6_inbusbout": (hw(socket_screw(3, 6)), {}),
        "m5x8_inbusbout": (hw(socket_screw(5, 8)), {}),
        "m5x10_inbusbout": (hw(socket_screw(5, 10)), {}),
        "m3x4x18_pasbout": (hw(shoulder_bolt(18)), {}),
        "m3x4x20_pasbout": (hw(shoulder_bolt(20)), {}),
        "m3_borgmoer": (hw(nut) + hw(ring, "nylon"), {}),
    }


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else KIT / "renders"); out.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[2:])
    for name, (meshes, kw) in jobs().items():
        if only and name not in only:
            continue
        render(meshes, out / f"{name}.png", **kw)
        print("ok", name)

import json
# Colours = print colours of the kit (see the original renders in the fiches).
# "pre": True = factory/pre-installed (threaded inserts): shown with their parent part, not listed as a step item.
CAT = [  # geom prefix -> (name, category)
 ("bayonet_screw_connector_with_set_screw_gripper_connection","Halberd-connectieplaat","green"),
 ("ruthex_rx_m3","M3-schroefdraadinzetstuk","insert"),
 ("ruthex_rx_m5","M5-schroefdraadinzetstuk","insert"),
 ("m2_5_threaded_insert","Schroefdraadinzetstuk (servo)","insert"),
 ("base_v5","Vingerbasis","green"),
 ("socket_head_cap_screw_iso_iso_4762_m3_x_6","M3 x 6-inbusbout","metal"),
 ("servo","MG90s-servo","servo"),
 ("socket_head_cap_screw_iso_iso_4762_m2_x_","M2 x 6-inbusbout","metal"),
 ("socket_head_cap_screw_iso_iso_4762_m2_5","M2,5 x 6-inbusbout","metal"),
 ("spur_gear_iso_iso_spur_gear_1m_10t","Tandwiel (d10, Z1, m10)","purple"),
 ("spur_gear_iso_iso_spur_gear_1m_14t","Klein tandwiel","pink"),
 ("spur_gear_large_d25","Groot tandwiel","pink"),
 ("spacer_for_large_spur_gear","Afstandhouder","pink"),
 ("geared_arm","Stang met tandwiel","purple"),
 ("non_geared_link","Stang zonder tandwiel","purple"),
 ("finger_link_v3","Stang voor de vingerverbinding","purple"),
 ("ridgid_rotational_geared_arm_v2","Rotatiearm lang","pink"),
 ("socket_head_cap_screw_iso_iso_4762_m4_x_20","M3 x 4 x 18-pasbout","metal"),
 ("socket_head_cap_screw_iso_iso_4762_m4_x_25","M3 x 4 x 20-pasbout","metal"),
 ("hex_nut","M3-borgmoer","metal"),
 ("finger_v1_dovetail_connector","Vingertop-zwaluwstaartverbinding","orange"),
 ("socket_head_cap_screw_iso_iso_4762_m5_x_8","M5 x 8-inbusbout","metal"),
 ("socket_head_cap_screw_iso_iso_4762_m5_x_12","M5 x 10-inbusbout","metal"),
 ("finger_extension_v3","Vingertop","orange"),
 ("finger_sensor_board","Sensorprint (vingertopsensor)","pcb"),
 ("sensor_sleeve_v4_tpu_cover","TPU-kapje","tpu"),
 ("sensor_sleeve_v4","Sensorbehuizing v4","maroon"),
]
def catalog(extra=()): return [{"match":m,"name":n,"cat":c,**({"pre":True} if c=="insert" else {})} for m,n,c in [*extra,*CAT]]
ins = lambda d: [f"ruthex_rx_m3_5_7_stp-{i}" for i in range(1,25)]
SC="socket_head_cap_screw_iso_iso_4762_"
NUT="hex_nut_style_1_gradeab_iso_iso_4032_m4_w_n-"
G10="spur_gear_iso_iso_spur_gear_1m_10t_20pa_5fw_s10a75h50l4_0n-"
GA="geared_arm_iso_spur_gear_1m_16t_20pa_3fw_s16a75h50l3_0n-"
def finger(side):
  A = side=="A"
  p = lambda a,b: a if A else b
  return dict(
   base=["base_v5-"+p("2","1")]+[SC+"m3_x_6_6c-"+str(i) for i in p([5,6,7,8],[1,2,3,4])]+["m2_5_threaded_insert_step-"+str(i) for i in p([3,4],[1,2])],
   servo=["servo-"+p("2","1")]+[SC+"m2_x_6_6c-"+str(i) for i in p([1,4],[2,3])],
   gear=[G10+p("2","1"), SC+"m2_5_x_5_5c-"+p("1","2")],
   geared=[GA+p("1","2"), SC+"m4_x_20_20c-"+p("2","7"), NUT+p("3","7")],
   nongeared=["non_geared_link-"+p("1","2"), SC+"m4_x_20_20c-"+p("4","5"), NUT+p("4","5")],
   link=["finger_link_v3-"+p("1","2"), "ruthex_rx_m5x9_5_step-"+p("2","1"), SC+"m4_x_20_20c-"+p("3","8"), NUT+p("2","8"), SC+"m4_x_20_20c-"+p("1","6"), NUT+p("1","6")],
   dove=["finger_v1_dovetail_connector-"+p("1","2"), SC+"m5_x_8_8c-"+p("1","2")],
   tip=["finger_extension_v3-"+p("1","2")],
   sensor=["finger_sensor_board_step-"+p("1","2"), "sensor_sleeve_v4-"+p("1","2")],
   cover=["sensor_sleeve_v4_tpu_cover-"+p("1","2")])
A,B=finger("A"),finger("B")
PLATE_TXT="Neem de Halberd-connectieplaat. De schroefdraadinzetstukken zitten al in de plaat. Kies rechts onderaan of je de grijper met 2 vingers (180° uit elkaar) of 3 vingers (120° uit elkaar) bouwt."
def others(first,last,fiche="1-3"):
  return {"fiche":fiche,"title":"Overige vingers","others":True,
   "text":{"2":f"Bouw de tweede vinger op dezelfde manier (stappen {first} tot {last}), 180° gedraaid aan de overkant van de connectieplaat.",
           "3":f"Bouw de tweede en derde vinger op dezelfde manier (stappen {first} tot {last}), telkens 120° verder gedraaid op de connectieplaat."},
   "add":[]}
linkage = {
 "id":"linkage","title":"Parallellogramgrijper","models":"models/linkage/","up":[0,0,1],
 "fiche":"Fiche 'Parallellogramgrijper' (video-stappen 1 tot 3)",
 # finger B in the CAD is finger A turned 180 deg; extra fingers are cloned from finger A in the viewer
 "hidden":[SC+"m2_5_x_5_5n-1"]+sum(B.values(),[]),
 "finger":{"axis":[0,0,1],"center":[16.35,39.53,0],"ids":sum(A.values(),[])},
 "catalog":catalog(),
 "steps":[
  {"fiche":1,"title":"Halberd-connectieplaat","text":PLATE_TXT,"add":["bayonet_screw_connector_with_set_screw_gripper_connection-1"]+ins(0)},
  {"fiche":1,"title":"Vingerbasis","text":"Plaats de vingerbasis op de connectieplaat en zet ze vast met 4 M3 x 6-inbusbouten.","add":A["base"]},
  {"fiche":1,"title":"Servo","text":"Schuif de servo in de vingerbasis en zet hem vast met 2 M2 x 6-inbusbouten.","add":A["servo"]},
  {"fiche":1,"title":"Tandwiel op de servo","text":"Zet het tandwiel (d10) op de as van de servo en zet het vast met een M2,5 x 6-inbusbout.","add":A["gear"]},
  {"fiche":2,"title":"Stang met tandwiel","text":"Monteer de stang met tandwiel op de vingerbasis met een pasbout en een borgmoer. Zorg dat de tanden in het tandwiel van de servo grijpen. Draai de borgmoer niet te vast: de stang moet vrij kunnen draaien.","add":A["geared"]},
  {"fiche":2,"title":"Stang zonder tandwiel","text":"Monteer de stang zonder tandwiel op de vingerbasis met een pasbout en een borgmoer.","add":A["nongeared"]},
  {"fiche":2,"title":"Stang voor de vingerverbinding","text":"Verbind beide stangen met de stang voor de vingerverbinding. Gebruik 2 pasbouten en 2 borgmoeren. Zo ontstaat het parallellogram.","add":A["link"]},
  {"fiche":3,"title":"Zwaluwstaartverbinding","text":"Zet de zwaluwstaartverbinding vast op de stang voor de vingerverbinding met een M5 x 8-inbusbout.","add":A["dove"]},
  {"fiche":3,"title":"Vingertop","text":"Schuif de vingertop op de zwaluwstaartverbinding.","add":A["tip"]},
  {"fiche":3,"title":"Sensorprint en sensorbehuizing (optioneel)","text":"Leg de sensorprint met de druksensor in de sensorbehuizing v4 (PLA) en plaats de behuizing op de vingertop.","add":A["sensor"]},
  {"fiche":3,"title":"TPU-kapje (optioneel)","text":"Klik het flexibele TPU-kapje op de sensorbehuizing, over de druksensor.","add":A["cover"]},
  others(2,11),
 ]}
SR="socket_head_cap_screw_iso_iso_4762_"
NR="hex_nut_style_1_gradeab_iso_iso_4032_m4_w_c-"
ROT_BASE=["base_v5-1"]+[SR+f"m3_x_6_6c-{i}" for i in range(1,5)]+["m2_5_threaded_insert_step-1","m2_5_threaded_insert_step-2"]
ROT_STEPS=[
  {"fiche":1,"title":"Vingerbasis","text":"Plaats de vingerbasis op de connectieplaat en zet ze vast met 4 M3 x 6-inbusbouten.","add":ROT_BASE},
  {"fiche":1,"title":"Servo","text":"Schuif de servo in de vingerbasis en zet hem vast met 2 M2 x 6-inbusbouten.","add":["servo-1",SR+"m2_x_10_10c-1",SR+"m2_x_10_10c-2"]},
  {"fiche":1,"title":"Klein tandwiel","text":"Zet het kleine tandwiel op de as van de servo en zet het vast met een M2,5 x 6-inbusbout.","add":["spur_gear_iso_iso_spur_gear_1m_14t_20pa_5fw_s14a75h50l4_0n-1",SR+"m2_5_x_4_4c-1"]},
  {"fiche":1,"title":"Groot tandwiel","text":"Plaats de afstandhouder en het grote tandwiel op de vingerbasis met een pasbout en een borgmoer. Zorg dat de tanden in het kleine tandwiel grijpen.","add":["spacer_for_large_spur_gear-1","spur_gear_large_d25_m1_z25_iso_spur_gear_1m_25t_20pa_3fw_s25-1",SR+"m4_x_25_25c-1",NR+"1"]},
  {"fiche":2,"title":"Rotatiearm","text":"Monteer de rotatiearm met een pasbout en een borgmoer. Hier zie je de lange rotatiearm; de korte rotatiearmen monteer je op dezelfde manier.","add":["ridgid_rotational_geared_arm_v2-1","ruthex_rx_m5x9_5_step-5",SR+"m4_x_25_25c-2",NR+"2"]},
  {"fiche":2,"title":"Zwaluwstaartverbinding","text":"Zet de zwaluwstaartverbinding vast op de rotatiearm met een M5 x 10-inbusbout.","add":["finger_v1_dovetail_connector-1",SR+"m5_x_12_12c-1"]},
  {"fiche":2,"title":"Vingertop","text":"Schuif de vingertop op de zwaluwstaartverbinding.","add":["finger_extension_v3-1"]},
  {"fiche":2,"title":"Sensorprint en sensorbehuizing (optioneel)","text":"Leg de sensorprint met de druksensor in de sensorbehuizing v4 (PLA) en plaats de behuizing op de vingertop.","add":["finger_sensor_board_step-1","sensor_sleeve_v4-1"]},
  {"fiche":2,"title":"TPU-kapje (optioneel)","text":"Klik het flexibele TPU-kapje op de sensorbehuizing, over de druksensor.","add":["sensor_sleeve_v4_tpu_cover-1"]},
]
rot = {
 "id":"rotational","title":"Rotatiegrijper","models":"models/rotational/","up":[0,-1,0],
 "fiche":"Fiche 'Rotatiegrijper' (video-stappen 1 en 2)",
 "hidden":[],"catalog":catalog(),
 "finger":{"axis":[0,1,0],"center":[17.55,0,77.23],"ids":[a for s in ROT_STEPS for a in s["add"]]},
 "steps":[{"fiche":1,"title":"Halberd-connectieplaat","text":PLATE_TXT,"add":["bayonet_screw_connector_with_set_screw_gripper_connection-1"]+ins(0)}]
   +ROT_STEPS+[others(2,10,"1-2")],
}
# Bayonet coupling (pols). All printed parts are green, as in the original renders.
BAY_CAT = [
 ("halberd_flange","Halberd-flens (pols)","green"),
 ("halberd_board_with_components","Halberd-print","pcb"),
 ("bayonet_screw_connector_halberd_arm_connection","Bajonet-schroefring armzijde","green"),
 ("bayonet_screw_connector_with_set_screw_bolt_head_holes","Bajonet-schroefring met gaten voor boutkoppen","green"),
 ("bayonet_pin_connector_halberd_arm_connection","Bajonet-pinconnector armzijde","green"),
 ("antenna_holder_for_bayonet","Antennehouder","green"),
 ("hex_nut_style_1_gradeab_iso_iso_4032_m2","M2-moer","metal"),
 ("hex_nut_style_1_gradeab_iso_iso_4032_m5","M5-moer","metal"),
 ("socket_head_cap_screw_iso_iso_4762_m3_x_5","M3 x 5-inbusbout","metal"),
 ("socket_button_head_screw_iso_iso_7380_m5_x_25","M5 x 25-bolkopbout","metal"),
 ("hexagon_socket_set_screw","Stelschroef (M5)","metal"),
]
BAY_M5NUT="hex_nut_style_1_gradeab_iso_iso_4032_m5_w_c-"
def bay_fix_instances(path):
  """The CAD has only 3 of the 4 M5 nuts: add the 4th under screw 4 (copy of nut 2, shifted in x)."""
  inst=json.load(open(path,encoding="utf-8"))
  if not any(i["id"]==BAY_M5NUT+"4" for i in inst):
    n2=next(i for i in inst if i["id"]==BAY_M5NUT+"2"); n3=next(i for i in inst if i["id"]==BAY_M5NUT+"3")
    dx=n3["center"][0]-n2["center"][0]
    n4=json.loads(json.dumps(n2)); n4["id"]=BAY_M5NUT+"4"; n4["matrix"][12]+=dx; n4["center"][0]=round(n4["center"][0]+dx,1)
    inst.append(n4); json.dump(inst,open(path,"w",encoding="utf-8"),indent=1)
bay_fix_instances("models/bayonet/instances.json")
BSC="socket_head_cap_screw_iso_iso_4762_"
bay = {
 "id":"bayonet","title":"Bajonetkoppeling","models":"models/bayonet/","up":[0,0,1],
 "fiche":None,"hidden":[],"catalog":catalog(BAY_CAT),
 "legend":{"green":"PLA groen – geprinte onderdelen"},
 "steps":[
  {"fiche":None,"title":"Halberd-flens","text":"Neem de Halberd-flens (pols). Dit is het middenstuk van de bajonetkoppeling: de Halberd-print en de antennehouder komen erop, de schroefringen komen erboven en eronder.","add":["halberd_flange-1"]},
  {"fiche":None,"title":"Halberd-print","text":"Leg de Halberd-print in de flens. Zet ze vast met 5 M2 x 6-inbusbouten en 5 M2-moeren. Let op dat de USB-C-connector en de pinheaders in de uitsparingen van de flens vallen.","add":["halberd_board_with_components_step-1"]+[BSC+f"m2_x_6_6n-{i}" for i in range(1,6)]+[f"hex_nut_style_1_gradeab_iso_iso_4032_m2_w_c-{i}" for i in range(1,6)]},
  {"fiche":None,"title":"Antennehouder","text":"Schuif de antennehouder tegen de zijkant van de flens en zet hem vast met 2 M3 x 5-inbusbouten.","add":["antenna_holder_for_bayonet_fr3-1",BSC+"m3_x_5_5c-1",BSC+"m3_x_5_5c-2"]},
  {"fiche":None,"title":"Schroefring armzijde","text":"Leg 4 M5-moeren in de zeshoekige uitsparingen van de bajonet-schroefring armzijde. Plaats de ring onder de flens.","add":["bayonet_screw_connector_halberd_arm_connection-1"]+[BAY_M5NUT+str(i) for i in range(1,5)]},
  {"fiche":None,"title":"Schroefring met gaten voor boutkoppen","text":"Plaats de schroefring met gaten voor boutkoppen bovenop de flens. Steek 4 M5 x 25-bolkopbouten door de ring en de flens en draai ze vast in de moeren onderaan.","add":["bayonet_screw_connector_with_set_screw_bolt_head_holes-1"]+[f"socket_button_head_screw_iso_iso_7380_m5_x_25_25n-{i}" for i in range(1,5)]},
  {"fiche":None,"title":"Halberd-connectieplaat","text":"Draai de Halberd-connectieplaat (grijperzijde) in de bovenste schroefring. Hierop monteer je later de grijper. Zet de plaat vast met de stelschroef. De schroefdraadinzetstukken zitten al in de plaat.","add":["bayonet_screw_connector_with_set_screw_gripper_connection-1","hexagon_socket_set_screw_cone_point_jis_jis_b_1177_cone_poin-1"]+ins(0)},
  {"fiche":None,"title":"Pinconnector armzijde","text":"De bajonet-pinconnector zit op de robotarm. Duw de koppeling op de pinconnector en draai tot ze vastklikt. Zo kan je de grijper snel wisselen.","add":["bayonet_pin_connector_halberd_arm_connection-1"]},
 ]}
import os
os.makedirs("steps",exist_ok=True)
CAT_ALL=CAT+BAY_CAT
for cfg in (linkage,rot,bay):
    inst={i["id"] for i in json.load(open(cfg["models"]+"instances.json"))}
    used=[a for s in cfg["steps"] for a in s["add"]]
    miss=[u for u in used if u not in inst]; dup={u for u in used if used.count(u)>1}
    left=inst-set(used)-set(cfg["hidden"])
    print(cfg["id"],"missing",miss,"dup",dup,"unused",sorted(left))
    unmatched={i for i in inst if not any(i.startswith(c[0]) for c in CAT_ALL)}
    print(" uncatalogued",unmatched, "finger ids missing",[f for f in cfg.get("finger",{}).get("ids",[]) if f not in inst])
    json.dump(cfg,open(f"steps/{cfg['id']}.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)

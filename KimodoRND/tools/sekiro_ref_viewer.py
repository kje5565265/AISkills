"""Standalone viser 3D web viewer for the extracted Sekiro DeflectGuardIdle reference pose.
Serves a rotatable stick-figure of the actual Sekiro animation (from Skeleton.xml + extracted anim transforms)."""
import xml.etree.ElementTree as ET, json, re, time
import numpy as np
import viser

SKEL=r"C:/UE5/sekiroTool/Export/Skeleton.xml"
ANIM=r"C:/UE5/AISkills/KimodoRND/Local/out/ref/a050_002000_alltracks_f45.json"

root=ET.fromstring(open(SKEL,encoding="utf-8",errors="ignore").read())
sk=[o for o in root.iter("hkobject") if o.get("class")=="hkaSkeleton"][0]
P=lambda n:[p for p in sk.findall("hkparam") if p.get("name")==n][0]
bone_names=[b.find("hkparam").text.strip() for b in P("bones").findall("hkobject")]
parents=[int(x) for x in P("parentIndices").text.split()]
tp=re.findall(r"\(([^)]*)\)",P("referencePose").text)
refT=[[float(x) for x in tp[i].split()] for i in range(0,len(tp),3)]
refQ=[[float(x) for x in tp[i+1].split()] for i in range(0,len(tp),3)]
N=len(bone_names)
at={t["name"]:t for t in json.load(open(ANIM))["tracks"]}
def mat(t,q):
    x,y,z,w=q;n=(x*x+y*y+z*z+w*w)**.5 or 1;x,y,z,w=x/n,y/n,z/n,w/n;M=np.eye(4)
    M[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]];M[:3,3]=t[:3];return M
world=[None]*N
def fk(i):
    if world[i] is not None:return world[i]
    nm=bone_names[i];L=mat(at[nm]["t"],at[nm]["q"]) if nm in at else mat(refT[i],refQ[i])
    p=parents[i];world[i]=(fk(p) if p>=0 else np.eye(4))@L;return world[i]
for i in range(N):fk(i)
pos={bone_names[i]:world[i][:3,3] for i in range(N)}
idx={n:i for i,n in enumerate(bone_names)}
keep=[n for n in bone_names if not re.search(r"Skirt|Twist|Target|dummy|Finger|Weapon|Shield|Case|_Po|Pectoral|Armor|camera|RootPos|RootRot|Collar|Hip$|Knee$|Shoulder$|Elbow$|Clavicle",n)]
ks=set(keep)
def nkp(i):
    p=parents[i]
    while p>=0 and bone_names[p] not in ks:p=parents[p]
    return p
edges=[(n,bone_names[nkp(idx[n])]) for n in keep if nkp(idx[n])>=0]
# center + Y-up: viser is Z-up by default; remap (X,Z,Y) so up=Y-> Z
def V(n):p=pos[n];return np.array([p[0],p[2],p[1]],dtype=np.float32)
allp=np.array([V(n) for n in keep]); ctr=allp.mean(0)

srv=viser.ViserServer(host="0.0.0.0", port=7861)
# bones as line segments
segs=[]; cols=[]
for a,b in edges:
    segs.append([V(a)-ctr, V(b)-ctr])
    c=(0.78,0.16,0.16) if a.startswith("R_") else ((0.08,0.4,0.75) if a.startswith("L_") else (0.2,0.2,0.2))
    cols.append([c,c])
segs=np.array(segs,dtype=np.float32); cols=(np.array(cols)*255).astype(np.uint8)
try:
    srv.scene.add_line_segments("skeleton", points=segs, colors=cols, line_width=4.0)
except Exception as e:
    print("add_line_segments failed:",e)
    for i,(a,b) in enumerate(edges):
        srv.scene.add_spline_catmull_rom(f"b{i}", positions=segs[i], line_width=4.0)
# joints + hands
jp=np.array([V(n)-ctr for n in keep],dtype=np.float32)
srv.scene.add_point_cloud("joints", points=jp, colors=(40,40,40), point_size=0.02)
srv.scene.add_point_cloud("R_hand", points=(V("R_Hand")-ctr)[None], colors=(255,0,0), point_size=0.05)
srv.scene.add_point_cloud("L_hand", points=(V("L_Hand")-ctr)[None], colors=(0,255,0), point_size=0.05)
print("Sekiro DeflectGuardIdle reference viewer running at http://localhost:7861")
while True: time.sleep(1)

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, FancyArrowPatch
import math

pos = {1:(0,200),2:(130,200),3:(260,270),4:(390,200),5:(520,270),6:(650,200),7:(780,200),
       8:(650,100),9:(780,0),10:(650,-70),11:(520,0),12:(390,0),13:(325,75),14:(260,0),15:(130,-70),16:(0,0)}
dec = {2,4,7,9,12,14}
E = [(1,2,""),(2,3,"V"),(2,4,"F"),(3,4,""),(4,5,"V"),(4,6,"F"),(5,6,""),(6,7,""),(7,8,"V"),(7,9,"F"),(8,11,""),
     (9,10,"V"),(9,11,"F"),(10,11,""),(11,12,""),(12,13,"V"),(12,14,"F"),(13,16,""),(14,15,"V"),(14,16,"F"),(15,16,"")]
R = 24
fig, ax = plt.subplots(figsize=(11, 5.2)); ax.set_aspect("equal"); ax.axis("off")
def borde(a, b):  # punto en el borde del nodo a hacia b
    (x1,y1),(x2,y2)=pos[a],pos[b]; d=math.hypot(x2-x1,y2-y1); r=R*1.25 if a in dec else R
    return x1+(x2-x1)/d*r, y1+(y2-y1)/d*r
for a,b,l in E:
    p1=borde(a,b); p2=borde(b,a)
    col = "#2a7f3f" if l=="V" else "#b23a3a" if l=="F" else "#1d3557"
    ax.add_patch(FancyArrowPatch(p1,p2,arrowstyle="-|>",mutation_scale=14,color=col,lw=1.5,shrinkA=0,shrinkB=0))
    if l:
        mx,my=(p1[0]+p2[0])/2,(p1[1]+p2[1])/2
        ax.text(mx+(0 if abs(p2[1]-p1[1])<5 else 14), my+(12 if abs(p2[1]-p1[1])<5 else 0), l, color=col, fontsize=12, fontweight="bold", ha="center", va="center")
for n,(x,y) in pos.items():
    if n in dec:
        s=R*1.25; ax.add_patch(Polygon([(x,y+s),(x+s,y),(x,y-s),(x-s,y)],closed=True,fc="#ffe8b0",ec="#1d3557",lw=1.6,zorder=3))
    else:
        ax.add_patch(Circle((x,y),R,fc="#c9e7d2" if n==16 else "#eef2f7",ec="#1d3557",lw=1.6,zorder=3))
    ax.text(x,y,str(n),ha="center",va="center",fontsize=12,fontweight="bold",zorder=4)
ax.text(0,255,"Inicio",fontsize=10,color="#555",ha="center")
ax.text(-40,0,"Fin",fontsize=10,color="#555",ha="right",va="center")
ax.set_xlim(-90,840); ax.set_ylim(-120,320)
plt.savefig("/home/claude/inventario/evidencias/grafo_flujo.png", dpi=200, bbox_inches="tight", facecolor="white")

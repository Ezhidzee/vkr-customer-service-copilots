"""Render Lab 3 models as PNG/SVG and export semantic sources.

Run from any directory: python docs/design/render_diagrams.py
Dependency: Pillow. Fonts: Arial (Windows) or DejaVu Sans (Linux).
The definitions below are the common source for images and model exports.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from html import escape

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "lab3"
INK = "#18324c"
BLUE = "#e9f2fb"
TEAL = "#e5f4ee"
GREY = "#f0f2f5"
ORANGE = "#fff1d9"
RED = "#fce9e9"
SCALE = 1.5


def font(size, bold=False):
    candidates = (["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
                  if bold else ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, round(size * SCALE))
    raise RuntimeError("Install Arial or DejaVu Sans with Cyrillic support")


class Canvas:
    def __init__(self, width, height, title, subtitle):
        self.width, self.height = width, height
        self.im = Image.new("RGB", (round(width*SCALE), round(height*SCALE)), "white")
        self.draw = ImageDraw.Draw(self.im)
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
                      '<rect width="100%" height="100%" fill="white"/>']
        self.text_checks = []
        self.text(50, 35, title, 34, bold=True)
        self.text(50, 84, subtitle, 22, color="#52677b")

    def coords(self, values):
        return tuple(round(v*SCALE) for v in values)

    def rect(self, x, y, w, h, fill="white", stroke=INK, radius=0, width=2):
        args = dict(fill=fill, outline=stroke, width=max(1, round(width*SCALE)))
        box = self.coords((x, y, x+w, y+h))
        if radius:
            self.draw.rounded_rectangle(box, radius=round(radius*SCALE), **args)
        else:
            self.draw.rectangle(box, **args)
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def line(self, points, color=INK, width=2, dashed=False, arrow=False, open_arrow=False):
        points = list(points)
        for (x1,y1),(x2,y2) in zip(points, points[1:]):
            if dashed:
                length=math.hypot(x2-x1,y2-y1)
                for d in range(0, max(1, math.ceil(length)), 15):
                    a,b=d/max(length,1), min(d+8,length)/max(length,1)
                    self.draw.line(self.coords((x1+(x2-x1)*a,y1+(y2-y1)*a,x1+(x2-x1)*b,y1+(y2-y1)*b)), fill=color, width=round(width*SCALE))
            else:
                self.draw.line([self.coords((x1,y1)),self.coords((x2,y2))],fill=color,width=round(width*SCALE))
        pts=" ".join(f"{x},{y}" for x,y in points)
        dash=' stroke-dasharray="8 7"' if dashed else ''
        self.parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{dash}/>')
        if arrow and len(points)>1:
            x,y=points[-1]; px,py=points[-2]; a=math.atan2(y-py,x-px)
            wing=[(x-14*math.cos(a)+6*math.sin(a),y-14*math.sin(a)-6*math.cos(a)),
                  (x,y),(x-14*math.cos(a)-6*math.sin(a),y-14*math.sin(a)+6*math.cos(a))]
            if open_arrow:
                self.line(wing,color,width)
            else:
                self.polygon(wing,color,color)

    def polygon(self, pts, fill="white", stroke=INK, width=2):
        self.draw.polygon([self.coords(p) for p in pts], fill=fill)
        self.draw.line([self.coords(p) for p in pts+[pts[0]]],fill=stroke,width=round(width*SCALE))
        s=" ".join(f"{x},{y}" for x,y in pts)
        self.parts.append(f'<polygon points="{s}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def ellipse(self, x,y,w,h,fill="white",stroke=INK,width=2):
        self.draw.ellipse(self.coords((x,y,x+w,y+h)),fill=fill,outline=stroke,width=round(width*SCALE))
        self.parts.append(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def text(self,x,y,value,size=22,bold=False,color=INK,anchor="left",width=None):
        f=font(size,bold)
        lines=[]
        for line in str(value).split("\n"):
            if width:
                words=line.split(); current=""
                for word in words:
                    candidate=(current+" "+word).strip()
                    if current and self.draw.textlength(candidate,font=f)>width*SCALE:
                        lines.append(current); current=word
                    else:
                        current=candidate
                lines.append(current)
            else:
                lines.append(line)
        for i,line in enumerate(lines):
            tw=self.draw.textlength(line,font=f)/SCALE
            xx=x-tw/2 if anchor=="middle" else x
            yy=y+i*size*1.35
            self.draw.text(self.coords((xx,yy)),line,font=f,fill=color,anchor="lt")
            weight="700" if bold else "400"
            self.parts.append(f'<text x="{xx}" y="{yy+size*0.84}" font-family="Arial,DejaVu Sans,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(line)}</text>')
            self.text_checks.append((xx,yy,tw,size*1.35,line))
        return len(lines)*size*1.35

    def label(self,x,y,value,size=20,width=None):
        lines=str(value).split("\n")
        tw=max((self.draw.textlength(v,font=font(size))/SCALE for v in lines),default=0)
        self.rect(x-7,y-4,tw+14,len(lines)*size*1.35+6,"white", "white",radius=3,width=0)
        self.text(x,y,value,size,width=width)

    def save(self,name):
        bad=[s for s in self.text_checks if s[0]<0 or s[1]<0 or s[0]+s[2]>self.width+1 or s[1]+s[3]>self.height+1]
        if bad:
            raise ValueError(f"Text outside canvas {name}: {bad}")
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/f"{name}.svg").write_text("\n".join(self.parts+["</svg>"]),encoding="utf-8")
        self.im.save(OUT/f"{name}.png",optimize=True)


def c4(name,title,subtitle,nodes,edges,boundary=None):
    c=Canvas(2250,1650,title,subtitle)
    palette={"Container":"#d3e6fb", "System":"#ccebd6", "Database":"#fff0bc",
             "External system":"#e2e2e2", "Person":"#e2e2e2"}
    if boundary:
        x,y,w,h=boundary
        c.rect(x,y,w,h,"#fafcff", "#8495a5",radius=15)
        c.text(x+20,y+18,"Система обработки коммуникаций",24,bold=True)
    for e in edges:
        c.line(e[2],dashed=False,arrow=True,color="#4a6781")
    for key,n in nodes.items():
        x,y,w,h,label,kind,tech=n
        fill=palette[kind]
        c.rect(x,y,w,h,fill,radius=14,width=2.5)
        c.text(x+w/2,y+16,f"«{kind}»",18,anchor="middle")
        hh=c.text(x+w/2,y+48,label,24,bold=True,anchor="middle",width=w-30)
        c.text(x+w/2,y+57+hh,tech,19,anchor="middle",width=w-30)
    for e in edges:
        c.label(e[3][0],e[3][1],e[4],19)
    kinds={n[5] for n in nodes.values()}
    legend=[]
    if "System" in kinds: legend.append((palette["System"],"Проектируемая система"))
    if "Container" in kinds: legend.append((palette["Container"],"Приложение / сервис системы"))
    if "Database" in kinds: legend.append((palette["Database"],"Хранилище данных"))
    if kinds & {"External system","Person"}:
        label="Пользователи и внешние системы" if "Person" in kinds else "Внешние системы"
        legend.append((palette["External system"],label))
    lx=50
    for fill,label in legend:
        c.rect(lx,1568,30,30,fill,INK,radius=3)
        c.text(lx+43,1571,label,20)
        lx+=43+c.draw.textlength(label,font=font(20))/SCALE+55
    c.save(name)
    src=["@startuml",f"title {title}","skinparam componentStyle rectangle"]
    if boundary: src += ['rectangle "Система обработки коммуникаций" {']
    for key,n in nodes.items():
        x,y,w,h,label,kind,tech=n
        inside=boundary and boundary[0]<=x and x+w<=boundary[0]+boundary[2] and y>=boundary[1]
        # All elements carry an explicit C4 abstraction stereotype; no remote includes.
        if boundary and not inside: continue
        literal=label.replace("\n","\\n")+"\\n["+tech.replace("\n","; ")+"]"
        src.append(f'rectangle "{literal}" as {key} <<{kind}>> {palette[kind]}')
    if boundary:
        src.append("}")
        for key,n in nodes.items():
            x,y,w,h,label,kind,tech=n
            if boundary[0]<=x and x+w<=boundary[0]+boundary[2] and y>=boundary[1]: continue
            literal=label.replace("\n","\\n")+"\\n["+tech.replace("\n","; ")+"]"
            src.append(f'rectangle "{literal}" as {key} <<{kind}>> {palette[kind]}')
    for a,b,_,_,label in edges: src.append(f"{a} --> {b} : "+label.replace("\n"," / "))
    src.append("@enduml")
    (OUT/f"{name}.puml").write_text("\n".join(src)+"\n",encoding="utf-8")


def sequence(name,title,actors,rows):
    width=2250; dx=300; xs={a[0]:200+i*dx for i,a in enumerate(actors)}
    height=260+len(rows)*90+100
    c=Canvas(width,height,title,"UML sequence · сплошная — сообщение; пунктир — ответ; открытая сплошная — асинхронное событие")
    for key,label in actors:
        x=xs[key]
        c.rect(x-130,145,260,90,BLUE,radius=5)
        c.text(x,166,label,22,bold=True,anchor="middle",width=235)
        c.line([(x,235),(x,height-50)],dashed=True,color="#8b9aaa")
    src=["@startuml",f"title {title}"]+[f'participant "{label}" as {key}' for key,label in actors]
    y=285; active_frames=[]
    for row in rows:
        kind=row[0]
        if kind in ("alt","opt","loop","group","par"):
            fx=65+len(active_frames)*28; fw=2110-len(active_frames)*56
            c.rect(fx,y-15,fw,70,"#f6f8fb", "#8e9faf")
            c.text(fx+20,y,kind+"  "+row[1],22,bold=True)
            active_frames.append((y-15,kind,fx,fw))
            src.append(kind+" "+row[1]); y+=90; continue
        if kind=="else":
            _,_,fx,fw=active_frames[-1]
            c.line([(fx,y+45),(fx+fw,y+45)],dashed=True,color="#8495a5")
            c.label(fx+25,y,row[1],21)
            src.append("else "+row[1]); y+=90;continue
        if kind=="end":
            top,_,fx,fw=active_frames.pop()
            c.line([(fx,top+70),(fx,y+35),(fx+fw,y+35),(fx+fw,top+70)],color="#8e9faf")
            src.append("end"); y+=90;continue
        if kind=="note":
            c.rect(75,y-8,2090,70,ORANGE,"#c9a466",radius=5)
            c.text(95,y+5,row[1],21)
            src.append("note over "+actors[0][0]+","+actors[-1][0]+" : "+row[1]);y+=90;continue
        _,a,b,label,reply=row
        x1,x2=xs[a],xs[b]
        if a==b:
            pts=[(x1,y+42),(x1+90,y+42),(x1+90,y+72),(x1,y+72)]
            c.label(x1-430 if x1>width-450 else x1+15,y-4,label,19)
        else:
            pts=[(x1,y+48),(x2,y+48)]
            c.label(min(x1,x2)+12,y-8,label,19)
        c.line(pts,dashed=reply is True,arrow=True,open_arrow=reply is True or reply=="async")
        connector=" ->> " if reply=="async" else " --> " if reply is True else " -> "
        src.append(a+connector+b+" : "+label)
        y+=90
    assert not active_frames
    c.save(name)
    (OUT/f"{name}.puml").write_text("\n".join(src+["@enduml"])+"\n",encoding="utf-8")


def er(name,title,entities,relations):
    c=Canvas(2400,1680,title,"ER · мощности min..max; PK — первичный ключ; FK — внешний; UQ — уникальный")
    for a,b,p1,p2,points,labelpos,label in relations:
        c.line(points,color="#58748d")
        if label: c.label(*labelpos,label,18)
    for key,(x,y,w,fields) in entities.items():
        h=62+len(fields)*33
        c.rect(x,y,w,h,"white",INK,radius=0)
        c.rect(x,y,w,52,BLUE,INK)
        c.text(x+16,y+13,key,23,bold=True)
        for i,field in enumerate(fields): c.text(x+16,y+67+i*33,field,21)
    # Cardinalities must be outside entity rectangles and above the edge layer.
    for a,b,p1,p2,points,labelpos,label in relations:
        x,y=points[0]; nx,ny=points[1]
        if nx!=x: sx,sy=(x+12 if nx>x else x-48),y-30
        else: sx,sy=x+10,(y+12 if ny>y else y-40)
        x,y=points[-1]; px,py=points[-2]
        if px!=x: ex,ey=(x-65 if px<x else x+14),y-30
        else: ex,ey=x+10,(y-40 if py<y else y+12)
        c.label(sx,sy,p1,20); c.label(ex,ey,p2,20)
    c.text(50,1608,"Модели M5 и M6 образуют общую схему; ссылки на сущности другого рисунка указаны в полях FK.",21)
    c.save(name)
    src=["erDiagram"]
    for key,(_,_,_,fields) in entities.items():
        src.append("    "+key+" {")
        known=set(); constraints=[]
        for field in fields:
            kind="PK" if field.startswith("PK ") else "FK" if field.startswith("FK ") else ""
            raw=re.sub(r"\([^)]*\)","",field)
            raw=re.sub(r"\b(PK|FK|UQ)\b","",raw).strip()
            if "+" in raw: constraints.append(raw)
            for value in re.split(r"[,+]",raw):
                fieldname=value.strip().split()[0]
                fieldname={"result":"result_id","attr":"attribute_id","pos":"position","communication":"communication_id"}.get(fieldname,fieldname)
                if fieldname in known: continue
                known.add(fieldname)
                dtype="boolean" if fieldname in {"current","required","secured","multiple"} else "string"
                src.append(f"        {dtype} {fieldname} {kind}".rstrip())
        src.append("    }")
        src.extend("    %% UNIQUE "+key+" ("+v+")" for v in constraints)
    for a,b,p1,p2,_,_,_ in relations:
        left="||" if p1=="1" else "o|"
        right="o{" if p2=="0..N" else "|{" if p2=="1..N" else "o|" if p2=="0..1" else "||"
        src.append(f'    {a} {left}--{right} {b} : "связь"')
    (OUT/f"{name}.mmd").write_text("\n".join(src)+"\n",encoding="utf-8")


NS={"bpmn":"http://www.omg.org/spec/BPMN/20100524/MODEL",
    "bpmndi":"http://www.omg.org/spec/BPMN/20100524/DI",
    "dc":"http://www.omg.org/spec/DD/20100524/DC",
    "di":"http://www.omg.org/spec/DD/20100524/DI",
    "xsi":"http://www.w3.org/2001/XMLSchema-instance"}
for p,u in NS.items(): ET.register_namespace(p,u)


def q(prefix,local): return "{"+NS[prefix]+"}"+local


def bpmn(name,title,height,lanes,nodes,flows,messages):
    width=2450
    c=Canvas(width,height,title,"BPMN 2.0 · два участника; контроль внутри пула; пунктир — сообщения клиента")
    c.rect(50,150,2350,120,GREY)
    c.text(90,190,"Клиент (внешний участник)",25,bold=True)
    c.rect(50,340,2350,height-420,"white",INK)
    c.text(70,357,"Обслуживание клиентской ситуации",23,bold=True)
    for label,y,h in lanes:
        c.rect(100,y,2300,h,"#fafcff" if label=="Система" else "white", "#acbac7")
        c.text(120,y+20,label,22,bold=True)
    for _,a,b,pts,label,lp in flows:
        c.line(pts,arrow=True)
    for event,x,label in messages:
        node=nodes[event];cx=node[1]+node[3]/2;top=node[2]
        c.line([(x,270),(x,top-25),(cx,top-25),(cx,top)],dashed=True,arrow=True,open_arrow=True)
        c.ellipse(x-5,265,10,10)
        c.label(x+12,287,label,19)
    for key,(kind,x,y,w,h,label,lane) in nodes.items():
        if kind in ("startEvent","intermediateCatchEvent","endEvent"):
            c.ellipse(x,y,w,h,width=5 if kind=="endEvent" else 2)
            if kind=="intermediateCatchEvent": c.ellipse(x+5,y+5,w-10,h-10)
            if kind!="endEvent":
                c.rect(x+w/2-13,y+h/2-9,26,18)
                c.line([(x+w/2-13,y+h/2-9),(x+w/2,y+h/2),(x+w/2+13,y+h/2-9)],width=1.5)
            c.text(x+w/2,y+h+16,label,21,anchor="middle",width=210)
        elif kind.endswith("Gateway"):
            c.polygon([(x+w/2,y),(x+w,y+h/2),(x+w/2,y+h),(x,y+h/2)],ORANGE)
            c.text(x+w/2,y+h/2-18,"+" if kind=="parallelGateway" else "×",32,bold=True,anchor="middle")
            c.text(x+w/2,y-70,label,21,anchor="middle",width=250)
        else:
            c.rect(x,y,w,h,TEAL if kind=="userTask" else BLUE,radius=14)
            if kind=="userTask":
                c.ellipse(x+16,y+12,12,12)
                c.line([(x+12,y+36),(x+12,y+31),(x+18,y+27),(x+26,y+27),(x+32,y+31),(x+32,y+36)])
            elif kind=="serviceTask":
                cog=[]
                for j in range(24):
                    a=j*math.pi/12; rr=14 if j%3!=1 else 10
                    cog.append((x+25+rr*math.cos(a),y+25+rr*math.sin(a)))
                c.polygon(cog,"white"); c.ellipse(x+20,y+20,10,10)
            text_height=c.text(x+w/2,y+48,label,23,bold=True,anchor="middle",width=w-24)
            if 48+text_height>h-(29 if kind=="subProcess" else 10):
                raise ValueError(f"Task label exceeds its rectangle: {name}/{key}")
            if kind=="subProcess":
                c.rect(x+w/2-12,y+h-28,24,24)
                c.text(x+w/2,y+h-29,"+",23,anchor="middle")
    for _,a,b,pts,label,lp in flows:
        if label: c.label(*lp,label,20)
    c.text(55,height-55,"Круг — событие; ромб × — выбор; ромб + — параллельность; блок с + — свёрнутый подпроцесс.",20)
    c.save(name)
    root=ET.Element(q("bpmn","definitions"),id=name.replace("-","_")+"_definitions",targetNamespace="https://example.org/thesis/design")
    process=ET.SubElement(root,q("bpmn","process"),id="bankProcess",isExecutable="false")
    lane_set=ET.SubElement(process,q("bpmn","laneSet"),id="bankLanes")
    for index,(label,y,h) in enumerate(lanes):
        lane=ET.SubElement(lane_set,q("bpmn","lane"),id=f"lane{index}",name=label)
        for key,node in nodes.items():
            if node[6]==index: ET.SubElement(lane,q("bpmn","flowNodeRef")).text=key
    for key,(kind,x,y,w,h,label,lane) in nodes.items():
        attrs={"id":key,"name":label.replace("\n"," ")}
        outgoing=[f for f in flows if f[1]==key]
        if kind.endswith("Gateway"):
            attrs["gatewayDirection"]="Diverging" if len(outgoing)>1 else "Converging"
        if kind=="exclusiveGateway":
            defaults=[f[0] for f in outgoing if f[4]=="Нет"]
            if defaults: attrs["default"]=defaults[0]
        el=ET.SubElement(process,q("bpmn",kind),**attrs)
        for fid,a,b,_,_,_ in flows:
            if b==key: ET.SubElement(el,q("bpmn","incoming")).text=fid
            if a==key: ET.SubElement(el,q("bpmn","outgoing")).text=fid
        if kind in ("startEvent","intermediateCatchEvent"):
            ET.SubElement(el,q("bpmn","messageEventDefinition"),id=key+"Message")
    for fid,a,b,pts,label,lp in flows:
        el=ET.SubElement(process,q("bpmn","sequenceFlow"),id=fid,sourceRef=a,targetRef=b,name=label)
        if nodes[a][0]=="exclusiveGateway" and label=="Да":
            condition=ET.SubElement(el,q("bpmn","conditionExpression"),{q("xsi","type"):"bpmn:tFormalExpression"})
            condition.text="draftSaved" if a=="saved" else "requiredFactsAvailable"
    collab=ET.SubElement(root,q("bpmn","collaboration"),id="collaboration")
    ET.SubElement(collab,q("bpmn","participant"),id="customer",name="Клиент")
    ET.SubElement(collab,q("bpmn","participant"),id="bank",name="Обслуживание клиентской ситуации",processRef="bankProcess")
    for i,(event,x,label) in enumerate(messages):
        ET.SubElement(collab,q("bpmn","messageFlow"),id=f"message{i}",sourceRef="customer",targetRef=event,name=label)
    diagram=ET.SubElement(root,q("bpmndi","BPMNDiagram"),id="diagram")
    plane=ET.SubElement(diagram,q("bpmndi","BPMNPlane"),id="plane",bpmnElement="collaboration")
    def shape(key,x,y,w,h,**attrs):
        element=ET.SubElement(plane,q("bpmndi","BPMNShape"),id=key+"Shape",bpmnElement=key,**attrs)
        ET.SubElement(element,q("dc","Bounds"),x=str(x),y=str(y),width=str(w),height=str(h))
    shape("customer",50,150,2350,120,isHorizontal="true")
    shape("bank",50,340,2350,height-420,isHorizontal="true")
    for i,(_,y,h) in enumerate(lanes): shape(f"lane{i}",100,y,2300,h,isHorizontal="true")
    for key,(kind,x,y,w,h,label,lane) in nodes.items():
        shape(key,x,y,w,h,**({"isExpanded":"false"} if kind=="subProcess" else {}))
    def edge(key,pts):
        el=ET.SubElement(plane,q("bpmndi","BPMNEdge"),id=key+"Edge",bpmnElement=key)
        for x,y in pts: ET.SubElement(el,q("di","waypoint"),x=str(x),y=str(y))
    for fid,_,_,pts,_,_ in flows: edge(fid,pts)
    for i,(event,x,label) in enumerate(messages):
        n=nodes[event]; edge(f"message{i}",[(x,270),(x,n[2]-25),(n[1]+n[3]/2,n[2]-25),(n[1]+n[3]/2,n[2])])
    ET.indent(root)
    ET.ElementTree(root).write(OUT/f"{name}.bpmn",encoding="utf-8",xml_declaration=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    c4("m1-context","M1 · Контекст системы","C4 · пользователи, система и внешние зависимости",{
      "operator":(70,170,380,190,"Оператор","Person","Ведёт разговор и проверяет черновик"),
      "ui":(820,170,470,190,"Операторское приложение","External system","Коммуникация и процедура"),
      "admin":(1650,170,480,190,"Аналитик / администратор","Person","Определяет схемы и правила"),
      "sources":(70,600,430,210,"Источники коммуникаций","External system","Транскрипции и события"),
      "system":(820,570,470,250,"Система обработки коммуникаций","System","События, БР и история\nКонтекст обращения (КО)"),
      "models":(70,1100,430,210,"Разрешённый сервис моделей","External system","LLM-шлюз и модель"),
      "consumer":(820,1100,470,210,"Потребители результатов","External system","Процедуры и API-клиенты")},[
      ("operator","ui",[(450,260),(820,260)],(500,222),"Работает через"),
      ("admin","system",[(1650,270),(1460,270),(1460,460),(1190,460),(1190,570)],(1468,385),"Настраивает"),
      ("ui","system",[(1050,360),(1050,570)],(1062,438),"События / черновики"),
      ("sources","system",[(500,700),(820,700)],(545,655),"События и текст"),
      ("system","models",[(820,770),(650,770),(650,1200),(500,1200)],(525,975),"Запрос генерации"),
      ("system","consumer",[(1050,820),(1050,1100)],(1070,941),"Предоставляет версии")])
    c4("m2-containers","M2 · Контейнеры проектируемого решения","C4 · стрелки подписаны протоколом; PostgreSQL разделён на логические схемы",{
      "ui":(980,135,340,160,"Приложение оператора","External system","WebSocket / REST"),
      "kafka":(40,430,350,170,"Брокер событий","External system","Kafka: события коммуникации"),
      "sources":(40,1210,350,190,"Источники текста","External system","Звонки / текущий чат; REST"),
      "llm":(1810,870,350,170,"LLM-шлюз и модель","External system","REST: генерация"),
      "ingress":(550,430,340,180,"Приёмник событий","Container","Java/Kotlin; стабильные ID"),
      "runner":(980,430,340,180,"Оркестратор","Container","Java/Kotlin; снимки и worker"),
      "config":(1390,430,300,180,"Конфигурации","Container","Версии; триггеры; политики"),
      "runtime":(550,870,340,180,"Состояние обработки","Database","PostgreSQL: inbox, job, snapshot"),
      "gateway":(980,870,340,180,"Шлюз генерации","Container","REST; сборка запроса модели"),
      "prompts":(1390,870,300,180,"Промпты","Container","Langfuse: шаблоны и версии"),
      "results":(980,1280,340,180,"Сервис контекстов","Container","REST; КО, БР, версии, доступ"),
      "resultdb":(1390,1280,300,180,"Контексты и БР","Database","PostgreSQL: схемы, EAV, история")},[
      ("ui","ingress",[(980,215),(720,215),(720,430)],(730,325),"WebSocket: событие"),
      ("kafka","ingress",[(390,510),(550,510)],(405,468),"Kafka"),
      ("ingress","runtime",[(710,610),(710,870)],(725,700),"SQL: inbox до ACK"),
      ("runner","runtime",[(1050,610),(1050,755),(820,755),(820,870)],(830,785),"SQL: задания"),
      ("config","runner",[(1390,520),(1320,520)],(1325,655),"Версия конфига"),
      ("runner","gateway",[(1150,610),(1150,870)],(1165,710),"REST: снимок"),
      ("gateway","prompts",[(1320,960),(1390,960)],(1322,1110),"API: шаблон"),
      ("gateway","llm",[(1320,1020),(1350,1020),(1350,1170),(1750,1170),(1750,960),(1810,960)],(1535,1185),"REST"),
      ("runner","sources",[(980,570),(930,570),(930,1130),(220,1130),(220,1210)],(460,1140),"REST: диалог"),
      ("runner","results",[(1320,590),(1368,590),(1368,1240),(1150,1240),(1150,1280)],(1160,1250),"REST: контекст / запись"),
      ("results","resultdb",[(1320,1370),(1390,1370)],(1325,1480),"SQL"),
      ("ui","results",[(1320,215),(1730,215),(1730,1530),(950,1530),(950,1370),(980,1370)],(1750,1480),"REST: чтение")],(490,335,1260,1230))

    actors=[("ui","Процедура"),("inbox","Приёмник"),("runner","Оркестратор"),("db","БД обработки"),("text","Источники текста"),("gen","Шлюз генерации"),("store","Сервис контекстов")]
    sequence("m3-block-sequence","M3 · Запуск БР на блоке процедуры",actors,[
      ("msg","ui","inbox","Событие: eventId, visitId, процедура, blockId","async"),
      ("msg","inbox","db","INSERT inbox; уникальный (source, eventId)",False),
      ("msg","db","inbox","COMMIT: событие принято",True),
      ("msg","inbox","ui","Подтверждение приёма",True),
      ("msg","runner","db","Выбрать событие и ревизию конфигурации",False),
      ("msg","runner","runner","Выбрать включённые типы БР",False),
      ("par","выбранный БР; диспетчер допускает не более P активных заданий"),
      ("msg","runner","db","Получить / создать логическое задание",False),
      ("msg","runner","store","Проверить ID КО, клиента и условия активности",False),
      ("msg","store","runner","Условия КО выполнены / причина отказа",True),
      ("alt","условия выполнены и есть обязательные данные оператора"),
      ("msg","runner","text","Получить выбранные звонки / текущий чат",False),
      ("msg","text","runner","Реплики, роли, время, статусы источников",True),
      ("alt","текст доступен и политика допускает его полноту"),
      ("msg","runner","db","Зафиксировать снимок, схему и параметры",False),
      ("msg","runner","gen","Снимок, модель, точная версия промпта",False),
      ("msg","gen","runner","Ответ и метаданные; шаблон из Langfuse",True),
      ("msg","runner","runner","Проверить один непустой JSON-объект",False),
      ("alt","объект допустим"),
      ("msg","runner","db","Принять кандидат с lease_token; READY_TO_SAVE",False),
      ("msg","runner","store","jobId, схема, значения, коммуникации",False),
      ("msg","store","runner","Схема проверена; версия сохранена / ошибка",True),
      ("msg","runner","db","Зафиксировать итог записи",False),
      ("else","некорректный объект"),
      ("msg","runner","db","FAILED_VALIDATION; результат не записывать",False),
      ("end",),
      ("else","пустой / недопустимо неполный вход"),
      ("msg","runner","db","SKIPPED / FAILED и точная причина",False),
      ("end",),
      ("else","условия не выполнены"),
      ("msg","runner","db","SKIPPED: КО / оператор / конфигурация",False),
      ("end",),
      ("else","другой выбранный тип БР"),
      ("msg","runner","runner","Независимое выполнение с другим jobId",False),
      ("end",),
      ("note","Каждый БР имеет отдельный статус; ошибка одного типа не отменяет успешно сохранённые результаты.")])
    actors2=[("broker","Kafka"),("ingress","Consumer"),("db","Inbox / задания"),("worker","Worker"),("text","Источник текста"),("gen","Шлюз генерации"),("store","Сервис контекстов")]
    sequence("m4-finish-sequence","M4 · Окончание, повторы и порядок версий",actors2,[
      ("msg","broker","ingress","CommunicationFinished: ID коммуникации","async"),
      ("msg","ingress","db","Устойчиво сохранить нормализованное событие",False),
      ("msg","db","ingress","COMMIT",True),
      ("msg","ingress","broker","ACK / commit offset после записи","async"),
      ("msg","worker","db","Создать / получить job; взять lease + token",False),
      ("alt","это повтор того же логического события"),
      ("msg","db","worker","Существующее задание / результат",True),
      ("else","новый запуск"),
      ("msg","worker","text","Проверить доступные фразы и маркер полноты",False),
      ("msg","text","worker","Текст и COMPLETE / PARTIAL / UNKNOWN",True),
      ("msg","worker","db","Снимок; параметры; revision_order",False),
      ("msg","worker","gen","Вызов по зафиксированному входу",False),
      ("msg","gen","worker","Кандидат / транспортная ошибка",True),
      ("alt","валидный кандидат; token попытки действителен"),
      ("msg","worker","db","Принять кандидат при актуальном lease_token",False),
      ("msg","db","worker","READY_TO_SAVE: неизменяемый пакет + attemptId",True),
      ("msg","worker","store","Запись: jobId + серия + revision_order",False),
      ("msg","store","store","Транзакция: схема; lock серии; UNIQUE jobId",False),
      ("alt","порядок выше текущего"),
      ("msg","store","store","Предыдущий current=false; новый current=true",False),
      ("else","старое задание завершилось позже нового"),
      ("msg","store","store","Сохранить только историческую версию",False),
      ("end",),
      ("msg","store","worker","ID сохранённой версии",True),
      ("msg","worker","db","SUCCEEDED; ссылка на результат",False),
      ("else","ошибка / срок / устаревшая попытка"),
      ("msg","worker","db","Повтор в пределах политики либо FAILED",False),
      ("end",),
      ("end",),
      ("note","Потерянный ответ записи: повтор с jobId возвращает ту же версию; повтор LLM после сбоя возможен.")])

    er("m5-context-er","M5 · События, коммуникации и снимки входа",{
      "client":(60,160,400,["PK client_id"]),
      "client_session":(60,400,400,["PK session_id","FK client_id","last_contact_at","expires_at"]),
      "communication":(60,760,450,["PK communication_id","FK session_id","channel, operator_id","started_at, received_at"]),
      "external_identity":(60,1170,450,["FK communication_id","UQ namespace + external_id"]),
      "inbound_event":(740,160,510,["PK event_pk","FK communication_id","UQ source + event_id","visit_id, context_id, occurred_at","received_at, trace_id"]),
      "generation_job":(740,650,510,["PK job_id","FK event_pk","UQ event_pk + result_type","config_revision, schema_version","prompt_version, revision_order","status, lease_token, deadline","accepted_attempt_id, candidate"]),
      "generation_attempt":(740,1200,510,["PK attempt_id","FK job_id","attempt_no, lease_token","status, error_code"]),
      "input_snapshot":(1610,650,570,["PK snapshot_id","FK job_id UQ","input_hash, policy","completeness, fixed_at"]),
      "snapshot_item":(1610,1010,570,["PK item_id","FK snapshot_id","FK communication_id","status, omission_reason"]),
      "snapshot_phrase":(1610,1340,570,["PK phrase_id","FK item_id","speaker, occurred_at","text, sequence_no"])},[
      ("client","client_session","1","0..N",[(260,255),(260,400)],(275,320),""),
      ("client_session","communication","1","0..N",[(260,594),(260,760)],(275,680),""),
      ("communication","external_identity","1","0..N",[(260,954),(260,1170)],(275,1080),""),
      ("communication","inbound_event","1","0..N",[(510,850),(620,850),(620,270),(740,270)],(525,705),"события"),
      ("communication","snapshot_item","1","0..N",[(510,920),(600,920),(600,1110),(1610,1110)],(1320,1064),"выбор источников"),
      ("inbound_event","generation_job","1","0..N",[(980,387),(980,650)],(995,510),"по типам БР"),
      ("generation_job","generation_attempt","1","0..N",[(980,943),(980,1200)],(995,1060),"попытки"),
      ("generation_job","input_snapshot","1","0..1",[(1250,800),(1610,800)],(1310,755),"вход задания"),
      ("input_snapshot","snapshot_item","1","0..N",[(1900,844),(1900,1010)],(1915,934),"источники"),
      ("snapshot_item","snapshot_phrase","1","0..N",[(1900,1204),(1900,1340)],(1915,1280),"реплики")])
    er("m6-results-er","M6 · Схемы, EAV и версии результата",{
      "request_context":(50,160,440,["PK context_id","client_id, state"]),
      "context_communication":(50,460,470,["FK context_id","FK communication_id (M5)","UQ context_id + communication_id"]),
      "result_series":(720,160,500,["PK series_id","FK context_id","UQ context_id + result_type","next_revision_order"]),
      "result_schema":(1460,160,410,["PK schema_version_id","UQ result_type + version"]),
      "schema_attribute":(1940,430,410,["PK attribute_id","FK schema_version_id","name, type, required","multiple, secured"]),
      "business_result":(720,700,530,["PK result_id","FK series_id","FK schema_version_id","FK job_id UQ (M5)","revision_order, current","snapshot_id (M5)","model, prompt, completeness"]),
      "result_value":(1940,970,410,["FK result_id","FK attribute_id","position, typed_value","UQ result + attr + pos"]),
      "result_communication":(50,850,450,["FK result_id","FK communication_id (M5)","UQ result + communication"]),
      "result_evidence":(1450,1370,550,["FK result_id","FK attribute_id","FK phrase_id (M5)","value_position"])},[
      ("request_context","result_series","1","0..N",[(490,250),(720,250)],(545,205),"КО"),
      ("request_context","context_communication","1","0..N",[(270,288),(270,460)],(285,355),"коммуникации КО"),
      ("result_series","business_result","1","0..N",[(980,354),(980,700)],(995,510),"версии"),
      ("result_schema","schema_attribute","1","0..N",[(1870,255),(2110,255),(2110,430)],(1895,280),"атрибуты"),
      ("result_schema","business_result","1","0..N",[(1600,288),(1600,560),(1170,560),(1170,700)],(1320,515),"схема версии"),
      ("schema_attribute","result_value","1","0..N",[(2140,624),(2140,970)],(2150,795),"значения"),
      ("business_result","result_value","1","0..N",[(1250,970),(1530,970),(1530,1070),(1940,1070)],(1560,1030),"EAV"),
      ("business_result","result_communication","1","1..N",[(720,920),(500,920)],(520,875),"источники"),
      ("business_result","result_evidence","1","0..N",[(980,993),(980,1450),(1450,1450)],(1000,1340),"основания полей")])

    asis={
      "start":("startEvent",200,505,60,60,"Первый звонок",0),
      "ask":("userTask",350,455,240,170,"Выяснить\nобстоятельства",0),
      "broken":("intermediateCatchEvent",700,505,60,60,"Звонок прерван\nдо сохранения",0),
      "repeat":("intermediateCatchEvent",980,505,60,60,"Повторное\nобращение",0),
      "read":("userTask",1120,455,240,170,"Открыть доступные\nзаписи",0),
      "enough":("exclusiveGateway",1470,495,80,80,"Нужных сведений\nдостаточно?",0),
      "again":("userTask",1490,780,280,150,"Повторно задать\nвопросы",0),
      "fill":("userTask",1840,455,260,170,"Вручную заполнить\nпроцедуру",0),
      "done":("endEvent",2180,505,60,60,"Сведения\nсохранены",0)}
    f=[("a1","start","ask",[(260,535),(350,535)],"",(0,0)),
       ("a2","ask","broken",[(590,535),(700,535)],"",(0,0)),
       ("a3","broken","repeat",[(760,535),(980,535)],"",(0,0)),
       ("a4","repeat","read",[(1040,535),(1120,535)],"",(0,0)),
       ("a5","read","enough",[(1360,535),(1470,535)],"",(0,0)),
       ("a6","enough","fill",[(1550,535),(1840,535)],"Да",(1660,495)),
       ("a7","enough","again",[(1510,575),(1510,690),(1630,690),(1630,780)],"Нет",(1530,650)),
       ("a8","again","fill",[(1770,855),(1970,855),(1970,625)],"",(0,0)),
       ("a9","fill","done",[(2100,535),(2180,535)],"",(0,0))]
    bpmn("m7-as-is","M7 · AS-IS: повторное обращение после обрыва",1200,[("Оператор",400,720)],asis,f,[("start",230,"Первый звонок"),("broken",730,"Обрыв связи"),("repeat",1010,"Новый звонок")])

    tobe={
      "start":("startEvent",200,510,60,60,"Начало звонка",0),
      "collect":("serviceTask",340,1030,240,160,"Инициировать сбор\nтранскрипции",1),
      "talk":("userTask",660,460,250,170,"Выяснить\nобстоятельства",0),
      "broken":("intermediateCatchEvent",1000,510,60,60,"Обрыв / конец\nкоммуникации",0),
      "fork":("parallelGateway",1150,500,80,80,"Две независимые\nветки",0),
      "repeat":("intermediateCatchEvent",1330,510,60,60,"Повторное\nобращение",0),
      "read":("serviceTask",1440,1030,250,160,"Получить черновик\nи источники",1),
      "review":("userTask",1510,460,240,170,"Проверить\nчерновик",0),
      "enough":("exclusiveGateway",1840,500,80,80,"Сведений\nдостаточно?",0),
      "ask":("userTask",1760,730,270,140,"Уточнить\nнедостающее",0),
      "confirm":("userTask",2010,460,220,170,"Заполнить и\nподтвердить",0),
      "done":("endEvent",2240,510,60,60,"Процедура\nпродолжена",0),
      "queue":("serviceTask",740,1390,260,160,"Поставить БР\nв устойчивую очередь",1),
      "generate":("subProcess",1140,1390,320,160,"Сформировать и\nсохранить результат",1),
      "saved":("exclusiveGateway",1640,1430,80,80,"Черновик\nсохранён?",1),
      "bgSuccess":("endEvent",1990,1440,60,60,"Доступен\nпотребителю",1),
      "bgFailed":("endEvent",1650,1690,60,60,"Без черновика:\nпричина сохранена",1)}
    f=[("t1","start","collect",[(230,570),(230,990),(460,990),(460,1030)],"",(0,0)),
       ("t2","collect","talk",[(580,1110),(620,1110),(620,545),(660,545)],"",(0,0)),
       ("t3","talk","broken",[(910,545),(1000,545)],"",(0,0)),
       ("t4","broken","fork",[(1060,540),(1150,540)],"",(0,0)),
       ("t5","fork","repeat",[(1230,540),(1330,540)],"",(0,0)),
       ("t6","repeat","read",[(1360,570),(1360,990),(1565,990),(1565,1030)],"",(0,0)),
       ("t7","read","review",[(1690,1110),(1730,1110),(1730,680),(1630,680),(1630,630)],"",(0,0)),
       ("t8","review","enough",[(1750,545),(1840,545)],"",(0,0)),
       ("t9","enough","confirm",[(1920,540),(2010,540)],"Да",(1940,500)),
       ("t10","enough","ask",[(1880,580),(1880,730)],"Нет",(1890,665)),
       ("t11","ask","confirm",[(2030,800),(2120,800),(2120,630)],"",(0,0)),
       ("t12","confirm","done",[(2230,545),(2240,545)],"",(0,0)),
       ("t13","fork","queue",[(1190,580),(1190,1280),(870,1280),(870,1390)],"Фоном",(950,1295)),
       ("t14","queue","generate",[(1000,1470),(1140,1470)],"",(0,0)),
       ("t15","generate","saved",[(1460,1470),(1640,1470)],"",(0,0)),
       ("t16","saved","bgSuccess",[(1720,1470),(1990,1470)],"Да",(1825,1430)),
       ("t17","saved","bgFailed",[(1680,1510),(1680,1690)],"Нет",(1695,1585))]
    bpmn("m8-to-be","M8 · TO-BE: фоновые результаты и продолжение обслуживания",1900,[("Оператор",400,530),("Система",930,890)],tobe,f,[("start",230,"Начало"),("broken",1030,"Обрыв связи"),("repeat",1360,"Новый звонок")])
    manifest={"models":[{"id":f"M{i}","stem":stem,"notation":notation} for i,stem,notation in [
      (1,"m1-context","C4"),(2,"m2-containers","C4"),(3,"m3-block-sequence","UML sequence"),(4,"m4-finish-sequence","UML sequence"),
      (5,"m5-context-er","ER"),(6,"m6-results-er","ER"),(7,"m7-as-is","BPMN 2.0"),(8,"m8-to-be","BPMN 2.0")]]}
    (OUT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Rendered {len(manifest['models'])} models into {OUT}")


if __name__=="__main__": main()

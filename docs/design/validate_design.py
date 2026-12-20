"""Check Lab 3 links, requirement coverage and diagram source integrity.

This checks documentation artifacts, not implementation acceptance criteria.
Run: python docs/design/validate_design.py
"""
from __future__ import annotations

from collections import defaultdict, deque
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/"docs/design/report.md"
ASSETS=ROOT/"assets/lab3"
NS={"b":"http://www.omg.org/spec/BPMN/20100524/MODEL", "di":"http://www.omg.org/spec/BPMN/20100524/DI"}


def require(condition,message):
    if not condition: raise AssertionError(message)


def check_bpmn(path):
    tree=ET.parse(path); root=tree.getroot()
    ids=[e.attrib["id"] for e in root.iter() if "id" in e.attrib]
    require(len(ids)==len(set(ids)),f"Duplicate XML IDs: {path.name}")
    process=root.find("b:process",NS)
    tags={"startEvent","endEvent","intermediateCatchEvent","userTask","serviceTask","subProcess","exclusiveGateway","parallelGateway"}
    nodes={e.attrib["id"]:e for e in process if e.tag.rsplit("}",1)[-1] in tags}
    flows=process.findall("b:sequenceFlow",NS)
    incoming=defaultdict(list); outgoing=defaultdict(list)
    for flow in flows:
        a,b=flow.attrib["sourceRef"],flow.attrib["targetRef"]
        require(a in nodes and b in nodes,"Dangling sequence flow")
        incoming[b].append(flow);outgoing[a].append(flow)
    starts=[]; ends=[]
    for key,node in nodes.items():
        tag=node.tag.rsplit("}",1)[-1]
        if tag=="startEvent":
            starts.append(key);require(not incoming[key],"Start event has incoming sequence")
        else: require(bool(incoming[key]),f"No incoming flow: {key}")
        if tag=="endEvent":
            ends.append(key);require(not outgoing[key],"End event has outgoing sequence")
        else: require(bool(outgoing[key]),f"No outgoing flow: {key}")
        if tag=="exclusiveGateway" and len(outgoing[key])>1:
            default=node.attrib.get("default")
            require(default in {f.attrib["id"] for f in outgoing[key]},"Missing XOR default")
            for f in outgoing[key]:
                require(f.attrib["id"]==default or f.find("b:conditionExpression",NS) is not None,"Missing XOR guard")
    reached=set(starts);todo=deque(starts)
    while todo:
        for flow in outgoing[todo.popleft()]:
            key=flow.attrib["targetRef"]
            if key not in reached: reached.add(key);todo.append(key)
    require(reached==set(nodes),f"Unreachable nodes: {set(nodes)-reached}")
    can_finish=set(ends);todo=deque(ends)
    while todo:
        for flow in incoming[todo.popleft()]:
            key=flow.attrib["sourceRef"]
            if key not in can_finish: can_finish.add(key);todo.append(key)
    require(can_finish==set(nodes),"Some nodes cannot reach an end")
    lane_refs=[e.text for e in process.findall("b:laneSet/b:lane/b:flowNodeRef",NS)]
    require(set(lane_refs)==set(nodes) and len(lane_refs)==len(nodes),"Lane membership mismatch")
    shape_refs={e.attrib["bpmnElement"] for e in root.findall(".//di:BPMNShape",NS)}
    require(set(nodes)<=shape_refs,"Missing BPMN DI shape")
    flow_ids={f.attrib["id"] for f in flows}
    flow_ids|={f.attrib["id"] for f in root.findall("b:collaboration/b:messageFlow",NS)}
    edge_refs={e.attrib["bpmnElement"] for e in root.findall(".//di:BPMNEdge",NS)}
    require(flow_ids<=edge_refs,"Missing BPMN DI edge")
    return len(nodes),len(flows)


def check_sequence(path):
    text=path.read_text(encoding="utf-8")
    require(text.startswith("@startuml") and text.rstrip().endswith("@enduml"),"Invalid PlantUML envelope")
    participants=set(re.findall(r'^participant ".*" as (\w+)$',text,re.M))
    stack=[]
    for line in text.splitlines():
        if re.match(r"^(alt|opt|par|loop|group) ",line): stack.append(line.split()[0])
        if line.startswith("else "):require(stack and stack[-1] in {"alt","par"},"Invalid else")
        if line=="end": require(bool(stack),"Unbalanced end");stack.pop()
        message=re.match(r"^(\w+) -{1,2}>{1,2} (\w+) :",line)
        if message: require(set(message.groups())<=participants,"Unknown lifeline")
    require(not stack,"Unclosed combined fragment")


def main():
    report=REPORT.read_text(encoding="utf-8")
    req_section=report.split("### 1.3.",1)[1].split("## 2.",1)[0]
    fr=set(re.findall(r"^\| (FR-\d+) \|",req_section,re.M))
    nfr=set(re.findall(r"^\| (NFR-\d+) \|",req_section,re.M))
    require(fr=={f"FR-{i:02}" for i in range(1,17)},"FR definitions mismatch")
    require(nfr=={f"NFR-{i:02}" for i in range(1,9)},"NFR definitions mismatch")
    all_refs=set(re.findall(r"\b(?:NFR|FR)-\d+\b",report))
    require(all_refs<=fr|nfr,"Undefined requirement reference")
    trace=report.split("### 6.1.",1)[1].split("### 6.2.",1)[0]
    for key in fr|nfr: require(key in trace,f"Missing trace entry: {key}")
    broken=[]
    for link in re.findall(r"\]\(([^)]+)\)",report):
        if link.startswith(("http://","https://","#")):continue
        file=link.split("#",1)[0]
        if not (REPORT.parent/file).exists():broken.append(link)
    require(not broken,f"Broken local links: {broken}")
    require("…" not in report and "Это шаблон" not in report,"Template content remains")
    manifest=json.loads((ASSETS/"manifest.json").read_text(encoding="utf-8"))["models"]
    require(len(manifest)==8 and len({m['notation'] for m in manifest})==4,"Model counts mismatch")
    require(len(re.findall(r"^\| (?:BPMN|ER-модель|C4:|UML:|DMN)",report,re.M))>=8,"Notation overview too short")
    bpmn_stats={}
    for model in manifest:
        stem=model["stem"]
        require(f"../../assets/lab3/{stem}.png" in report,f"Unembedded model {stem}")
        ET.parse(ASSETS/(stem+".svg"))
        with Image.open(ASSETS/(stem+".png")) as image:
            require(image.width>=2000 and image.height>=1000,f"Insufficient raster size: {stem}")
            image.verify()
        if model["notation"]=="BPMN 2.0":bpmn_stats[stem]=check_bpmn(ASSETS/(stem+".bpmn"))
        if model["notation"]=="UML sequence":check_sequence(ASSETS/(stem+".puml"))
    for path in [REPORT,*ASSETS.glob("*.svg"),*ASSETS.glob("*.puml"),*ASSETS.glob("*.mmd"),*ASSETS.glob("*.bpmn")]:
        text=path.read_text(encoding="utf-8")
        require("\ufffd" not in text,f"Replacement character: {path}")
        require(all(line==line.rstrip() for line in text.splitlines()),f"Trailing whitespace: {path}")
    print(json.dumps({"status":"passed","functional_requirements":len(fr),"nonfunctional_requirements":len(nfr),"models":len(manifest),"notations":4,"bpmn_graphs":bpmn_stats,"local_links":"valid","images":"valid"},ensure_ascii=True,indent=2))


if __name__=="__main__":main()

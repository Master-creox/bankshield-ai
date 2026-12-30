"""Phase 5 (v1.3.0): streaming simulation, fraud rings, risk journey,
ML model registry simulation. Synthetic/defensive prototype only.
No real Kafka, bank system, customer, or ML training data is used."""
from __future__ import annotations
import hashlib, json, threading
from collections import defaultdict, deque
from datetime import datetime, timezone

VERSION="1.3.0"; PHASE="phase-5"
def _now(): return datetime.now(timezone.utc).isoformat()

class StreamBroker:
    """Kafka-like in-process stream: topics, partitions, offsets, groups."""
    def __init__(self, partitions=3, retention=1000):
        self.partitions=partitions; self.retention=retention
        self.topics={}; self.groups={}; self.lock=threading.Lock()
    def _topic(self,name):
        return self.topics.setdefault(name,[deque(maxlen=self.retention) for _ in range(self.partitions)])
    def publish(self,topic,key,payload):
        with self.lock:
            parts=self._topic(topic)
            p=int(hashlib.sha256(str(key).encode()).hexdigest()[:8],16)%self.partitions
            offset=(parts[p][-1]["offset"]+1) if parts[p] else 0
            rec={"topic":topic,"partition":p,"offset":offset,"key":str(key),
                 "payload":payload,"timestamp":_now(),"data":"synthetic only"}
            parts[p].append(rec); return rec
    def poll(self,topic,group="soc",max_records=50):
        with self.lock:
            parts=self._topic(topic); committed=self.groups.setdefault((topic,group),[0]*self.partitions)
            out=[]
            for p in range(self.partitions):
                for rec in parts[p]:
                    if rec["offset"]>=committed[p] and len(out)<max_records: out.append(rec)
            return {"topic":topic,"group":group,"records":out,"count":len(out),
                    "committed_offsets":list(committed),"lag":self._lag(topic,group),
                    "simulation":True,"note":"Kafka-like in-process simulation; no real Kafka cluster"}
    def commit(self,topic,group="soc"):
        with self.lock:
            parts=self._topic(topic)
            offsets=[(parts[p][-1]["offset"]+1 if parts[p] else 0) for p in range(self.partitions)]
            self.groups[(topic,group)]=offsets
            return {"topic":topic,"group":group,"committed_offsets":offsets,"lag":0}
    def _lag(self,topic,group):
        parts=self._topic(topic); committed=self.groups.get((topic,group),[0]*self.partitions)
        return sum(max(0,(parts[p][-1]["offset"]+1 if parts[p] else 0)-committed[p]) for p in range(self.partitions))
    def status(self):
        with self.lock:
            return {"simulation":True,"broker":"in-process Kafka-like","partitions_per_topic":self.partitions,
                    "topics":{t:{"records":sum(len(p) for p in parts),
                                  "partition_offsets":[(p[-1]["offset"]+1 if p else 0) for p in parts]}
                              for t,parts in self.topics.items()},
                    "consumer_groups":[{"topic":t,"group":g,"committed_offsets":o,"lag":self._lag(t,g)}
                                       for (t,g),o in self.groups.items()],
                    "data":"synthetic only"}
    def simulate(self,count=30):
        count=max(1,min(int(count),500)); published=[]
        for i in range(count):
            suspicious=i%5==0
            published.append(self.publish("transactions",f"ACC-{1000+i%8}",{
                "transaction_id":f"STREAM-{i+1}","amount":90000 if suspicious else 1200+i,
                "channel":"upi","risk_score":92 if suspicious else 12,
                "decision":"BLOCK" if suspicious else "ALLOW"}))
        polled=self.poll("transactions","soc",max_records=count)
        return {"published":count,"polled":polled["count"],"lag_before_commit":polled["lag"],
                "blocked":sum(1 for r in published if r["payload"]["decision"]=="BLOCK"),
                "allowed":sum(1 for r in published if r["payload"]["decision"]=="ALLOW"),
                "status":self.status(),"simulation":True,"data":"synthetic only"}

def fraud_rings(graph,min_size=3):
    """Union-find clustering over transfers + shared device/IP."""
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[rb]=ra
    for e in graph.edges: union(e["src"],e["dst"])
    for mapping in (graph.device_accounts,graph.ip_accounts):
        for accounts in mapping.values():
            accounts=sorted(accounts)
            for other in accounts[1:]: union(accounts[0],other)
    clusters=defaultdict(list)
    for acc in list(parent): clusters[find(acc)].append(acc)
    suspects={s["account"]:s for s in graph.suspects()}
    rings=[]
    for idx,members in enumerate(sorted((sorted(m) for m in clusters.values() if len(m)>=min_size),key=len,reverse=True),1):
        member_set=set(members); edges=[e for e in graph.edges if e["src"] in member_set and e["dst"] in member_set]
        shared_devices=[d for d,a in graph.device_accounts.items() if len(a&member_set)>=2]
        shared_ips=[i for i,a in graph.ip_accounts.items() if len(a&member_set)>=2]
        risk=min(100,round(max([suspects.get(m,{}).get("risk_score",0) for m in members]+[0])
                           + min(25,len(members)*2) + (15 if shared_devices or shared_ips else 0)))
        rings.append({"ring_id":f"RING-{idx}","members":members,"size":len(members),
                      "internal_transactions":len(edges),
                      "internal_amount_inr":round(sum(e["amount"] for e in edges)),
                      "shared_devices":shared_devices,"shared_ips":shared_ips,
                      "suspects":[m for m in members if m in suspects],
                      "risk_score":risk,
                      "explanation":"connected by transfers and/or shared device/IP; review signal, not proof"})
    return {"rings":rings,"ring_count":len(rings),"min_size":min_size,
            "method":"union-find graph clustering","data":"synthetic only"}

def risk_journey(account_id,decisions,alerts):
    events=[]
    for d in decisions:
        if account_id in (d.get("account_id"),d.get("from_account"),d.get("to_account")):
            events.append({"timestamp":d.get("created_at") or d.get("timestamp"),
                           "type":"decision","decision":d.get("decision"),
                           "risk_score":d.get("score") or d.get("risk_score"),
                           "summary":f"{d.get('decision','decision')} score {d.get('score',d.get('risk_score','?'))}"})
    for a in alerts:
        if a.get("account_id")==account_id:
            events.append({"timestamp":a.get("created_at"),"type":"alert",
                           "decision":a.get("status"),"risk_score":a.get("score"),
                           "summary":a.get("title") or a.get("reason") or "alert"})
    events.sort(key=lambda e:e["timestamp"] or "")
    scores=[e["risk_score"] for e in events if isinstance(e["risk_score"],(int,float))]
    trend="insufficient data"
    if len(scores)>=2: trend="rising" if scores[-1]>scores[0]+10 else "falling" if scores[-1]<scores[0]-10 else "stable"
    return {"account_id":account_id,"events":events,"event_count":len(events),
            "peak_risk":max(scores) if scores else 0,"latest_risk":scores[-1] if scores else 0,
            "trend":trend,"data":"synthetic only",
            "note":"timeline is an analyst review aid, not proof of fraud"}

class ModelRegistry:
    """ML registry/versioning simulation; metrics are synthetic examples."""
    def __init__(self):
        self.models={}
        self.register("isolation-forest","1.0.0",{"precision":0.91,"recall":0.88,"f1":0.895},"champion")
        self.register("isolation-forest","1.1.0",{"precision":0.93,"recall":0.90,"f1":0.915},"challenger")
        self.register("graph-risk","1.0.0",{"precision":0.89,"recall":0.86,"f1":0.875},"champion")
    def register(self,name,version,metrics,stage="staging"):
        if stage not in ("staging","challenger","champion","archived"): raise ValueError("invalid stage")
        for k,v in metrics.items():
            if not isinstance(v,(int,float)) or not 0<=v<=1: raise ValueError(f"metric {k} must be 0..1")
        rec={"name":name,"version":version,"stage":stage,"metrics":metrics,
             "registered_at":_now(),"simulation":True,"data":"synthetic only",
             "checksum":hashlib.sha256(json.dumps([name,version,metrics],sort_keys=True).encode()).hexdigest()}
        self.models.setdefault(name,{})[version]=rec; return rec
    def promote(self,name,version):
        versions=self.models.get(name,{})
        if version not in versions: return None
        for rec in versions.values():
            if rec["stage"]=="champion": rec["stage"]="archived"
        versions[version]["stage"]="champion"; versions[version]["promoted_at"]=_now()
        return versions[version]
    def compare(self,name):
        versions=sorted(self.models.get(name,{}).values(),key=lambda r:r["version"])
        champion=next((r for r in versions if r["stage"]=="champion"),None)
        challenger=next((r for r in versions if r["stage"]=="challenger"),None)
        delta=None
        if champion and challenger:
            delta={k:round(challenger["metrics"].get(k,0)-champion["metrics"].get(k,0),4)
                   for k in ("precision","recall","f1")}
        return {"name":name,"versions":versions,"champion":champion,"challenger":challenger,
                "challenger_delta":delta,"simulation":True,
                "note":"synthetic example metrics; no real model was trained on bank data"}
    def drift(self,name,current_f1):
        champion=next((r for r in self.models.get(name,{}).values() if r["stage"]=="champion"),None)
        if not champion: return None
        drop=round(champion["metrics"].get("f1",0)-current_f1,4)
        return {"name":name,"champion_version":champion["version"],
                "baseline_f1":champion["metrics"].get("f1"),"current_f1":current_f1,
                "f1_drop":drop,"drift_detected":drop>=0.05,
                "action":"review/retrain simulation" if drop>=0.05 else "monitor",
                "simulation":True,"data":"synthetic only"}
    def list(self):
        return {"models":[r for versions in self.models.values() for r in versions.values()],
                "simulation":True,"data":"synthetic only",
                "note":"registry/versioning simulation; metrics are synthetic examples"}

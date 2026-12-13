"""Additive relational schema + immutable job-event log; retains original snapshots."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,sqlite3,time
from sqlalchemy import create_engine,event,inspect,text,select,func,ForeignKey,UniqueConstraint,String,Text,Integer,Float
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from .schemas import Snapshot
from .state import require_transition,TERMINAL

def utc(): return datetime.now(timezone.utc).isoformat()
def key(*parts): return hashlib.sha256(":".join(parts).encode()).hexdigest()[:32]
class Base(DeclarativeBase): pass
class Investigation(Base):
    __tablename__="investigations"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    payload:Mapped[str]=mapped_column(Text)
    created:Mapped[str]=mapped_column(String(32))  # compatibility
    input_type:Mapped[str|None]=mapped_column(String(20))
    input_text:Mapped[str|None]=mapped_column(Text)
    input_url:Mapped[str|None]=mapped_column(Text)
    language:Mapped[str|None]=mapped_column(String(20))
    region:Mapped[str|None]=mapped_column(String(100))
    claimed_date:Mapped[str|None]=mapped_column(String(40))
    user_context:Mapped[str|None]=mapped_column(Text)
    status:Mapped[str|None]=mapped_column(String(20))
    current_stage:Mapped[str|None]=mapped_column(String(20))
    created_at:Mapped[str|None]=mapped_column(String(40))
    updated_at:Mapped[str|None]=mapped_column(String(40))
    completed_at:Mapped[str|None]=mapped_column(String(40))
    error_code:Mapped[str|None]=mapped_column(String(40))
class Claim(Base):
    __tablename__="claims"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    investigation_id:Mapped[str]=mapped_column(ForeignKey("investigations.id",ondelete="CASCADE"),index=True)
    ordinal:Mapped[int]=mapped_column(Integer)
    original_text:Mapped[str]=mapped_column(Text)
    normalized_claim:Mapped[str]=mapped_column(Text)
    claim_type:Mapped[str|None]=mapped_column(String(40))
    entities_json:Mapped[str|None]=mapped_column(Text)
    claimed_location:Mapped[str|None]=mapped_column(Text)
    claimed_date:Mapped[str|None]=mapped_column(String(40))
    implied_conclusion:Mapped[str|None]=mapped_column(Text)
    timestamp_start:Mapped[float|None]=mapped_column(Float)
    timestamp_end:Mapped[float|None]=mapped_column(Float)
    extraction_metadata:Mapped[str|None]=mapped_column(Text)
    __table_args__=(UniqueConstraint("investigation_id","ordinal"),)
class EvidenceGroup(Base):
    __tablename__="evidence_groups"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    investigation_id:Mapped[str]=mapped_column(ForeignKey("investigations.id",ondelete="CASCADE"),index=True)
    representative_evidence_id:Mapped[str|None]=mapped_column(String(32))
    group_type:Mapped[str]=mapped_column(String(40))
    attribution:Mapped[str]=mapped_column(Text)
    dependency_basis:Mapped[str]=mapped_column(Text)
    created_at:Mapped[str]=mapped_column(String(40))
class Evidence(Base):
    __tablename__="evidence"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    investigation_id:Mapped[str]=mapped_column(ForeignKey("investigations.id",ondelete="CASCADE"),index=True)
    public_id:Mapped[str]=mapped_column(String(32))
    provider:Mapped[str]=mapped_column(String(60))
    source_url:Mapped[str]=mapped_column(Text)
    canonical_url:Mapped[str]=mapped_column(Text)
    publisher:Mapped[str|None]=mapped_column(Text)
    title:Mapped[str]=mapped_column(Text)
    content:Mapped[str]=mapped_column(Text)
    published_at:Mapped[str|None]=mapped_column(String(80))
    retrieved_at:Mapped[str|None]=mapped_column(String(40))
    content_hash:Mapped[str]=mapped_column(String(64),index=True)
    evidence_group_id:Mapped[str]=mapped_column(ForeignKey("evidence_groups.id",ondelete="CASCADE"))
    extraction_status:Mapped[str]=mapped_column(String(40))
    metadata_json:Mapped[str]=mapped_column(Text)
    __table_args__=(UniqueConstraint("investigation_id","canonical_url"),)
class ClaimEvidence(Base):
    __tablename__="claim_evidence"
    claim_id:Mapped[str]=mapped_column(ForeignKey("claims.id",ondelete="CASCADE"),primary_key=True)
    evidence_id:Mapped[str]=mapped_column(ForeignKey("evidence.id",ondelete="CASCADE"),primary_key=True)
    relevance_score:Mapped[float]=mapped_column(Float)
    stance:Mapped[str]=mapped_column(String(30))
    supporting_excerpt:Mapped[str|None]=mapped_column(Text)
    excerpt_start:Mapped[int|None]=mapped_column(Integer)
    excerpt_end:Mapped[int|None]=mapped_column(Integer)
    analysis_json:Mapped[str|None]=mapped_column(Text)
class Verdict(Base):
    __tablename__="verdicts"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    claim_id:Mapped[str]=mapped_column(ForeignKey("claims.id",ondelete="CASCADE"),index=True)
    label:Mapped[str]=mapped_column(String(30))
    rationale:Mapped[str]=mapped_column(Text)
    model:Mapped[str|None]=mapped_column(String(40))
    limitations:Mapped[str]=mapped_column(Text)
class Report(Base):
    __tablename__="reports"
    investigation_id:Mapped[str]=mapped_column(ForeignKey("investigations.id",ondelete="CASCADE"),primary_key=True)
    schema_version:Mapped[int]=mapped_column(Integer)
    report_json:Mapped[str]=mapped_column(Text)
    created_at:Mapped[str]=mapped_column(String(40))
class JobEvent(Base):
    __tablename__="job_events"
    investigation_id:Mapped[str]=mapped_column(ForeignKey("investigations.id",ondelete="CASCADE"),primary_key=True)
    sequence_number:Mapped[int]=mapped_column(Integer,primary_key=True)
    stage:Mapped[str]=mapped_column(String(20))
    message:Mapped[str]=mapped_column(Text)
    snapshot:Mapped[str]=mapped_column(Text)
    created_at:Mapped[str]=mapped_column(String(40))

ADDITIVE_FIELDS={c.name:str(c.type) for c in Investigation.__table__.columns if c.name not in {"id","payload","created"}}

class Repository:
    def __init__(self,path:Path):
        self.path=Path(path)
        self.engine=create_engine("sqlite:///"+str(self.path),connect_args={"check_same_thread":False})
        @event.listens_for(self.engine,"connect")
        def config(conn,_):
            cursor=conn.cursor(); cursor.execute("PRAGMA foreign_keys=ON");cursor.execute("PRAGMA journal_mode=WAL");cursor.close()
    def initialize(self):
        old=inspect(self.engine).has_table("investigations")
        if old:
            present={x["name"] for x in inspect(self.engine).get_columns("investigations")}
            missing={n:t for n,t in ADDITIVE_FIELDS.items() if n not in present}
            if missing:
                backup=self.path.parent.parent/".tools"/"db-backups" if self.path.name=="truthlens.sqlite3" else self.path.parent/"backup"
                backup.mkdir(exist_ok=True,parents=True)
                target=backup/f"truthlens-before-schema-{time.time_ns()}.sqlite3"
                with sqlite3.connect(self.path) as source,sqlite3.connect(target) as destination: source.backup(destination)
                with self.engine.begin() as conn:
                    for name,kind in missing.items(): conn.execute(text(f"ALTER TABLE investigations ADD COLUMN {name} {kind}"))
        Base.metadata.create_all(self.engine)
        with self.engine.begin() as conn:
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_investigations_stage ON investigations (current_stage)"))
        # Normalize previous snapshots only; do not create fictional historical job events.
        with Session(self.engine) as session:
            for row in session.scalars(select(Investigation).where(Investigation.current_stage==None)):
                data=json.loads(row.payload); snapshot=Snapshot.model_validate(data)
                if snapshot.stage in TERMINAL and snapshot.verdict=="pending":
                    label=snapshot.assessment.removeprefix("Provisional: ").casefold()
                    snapshot.verdict=label if label in {"supported","contradicted","mixed","insufficient"} else "insufficient"
                self._project(session,row,snapshot,legacy=True)
            session.commit()
        # Processes cannot resume old background tasks; record an actual interruption now.
        with Session(self.engine) as session:
            abandoned=[json.loads(r.payload) for r in session.scalars(select(Investigation).where(Investigation.current_stage.not_in(TERMINAL)))]
        for data in abandoned:
            data.update(stage="failed",verdict="insufficient",error_code="interrupted",explanation="Local worker was interrupted before completion. Retry as a new investigation.")
            self.save(data["id"],data)
    def _project(self,s,row,d,legacy=False):
        inp=d.input; now=utc()
        row.input_type="text";row.input_text=inp.text;row.input_url=inp.source if inp.source.startswith("https://") else None
        row.language=inp.language;row.region=inp.region;row.claimed_date=inp.date
        row.user_context=inp.model_dump_json();row.status=d.stage if d.stage in TERMINAL else "running" if d.stage!="queued" else "queued"
        row.current_stage=d.stage;row.created_at=row.created_at or datetime.fromtimestamp(float(row.created),timezone.utc).isoformat()
        row.updated_at=None if legacy else now;row.completed_at=(None if legacy else now) if d.stage in TERMINAL else None;row.error_code=d.error_code
        row.payload=d.model_dump_json()
        for i,value in enumerate(d.claims):
            s.merge(Claim(id=key(d.id,"claim",str(i)),investigation_id=d.id,ordinal=i,original_text=value,normalized_claim=value,claimed_location=inp.region,claimed_date=inp.date,extraction_metadata=json.dumps({"extractor":d.extractor})))
        s.flush()
        groups={}
        claim_results = {result.claim_index: result for result in d.claim_results}
        for e in d.evidence:
            g=key(d.id,"group",e.dependency_group);eid=key(d.id,"evidence",e.id)
            if g not in groups:
                groups[g]=eid
                existing=s.get(EvidenceGroup,g)
                if not existing: s.add(EvidenceGroup(id=g,investigation_id=d.id,representative_evidence_id=eid,group_type="heuristic",attribution=e.dependency_group,dependency_basis=json.dumps({"basis": e.dependency_reasons}),created_at=now))
            s.flush()
            current=s.get(Evidence,eid)
            canonical=getattr(e,"canonical_url",None) or e.url
            s.merge(Evidence(id=eid,investigation_id=d.id,public_id=e.id,provider=e.provider,source_url=e.url,canonical_url=canonical,publisher=e.domain,title=e.title,content=e.excerpt,published_at=e.date,retrieved_at=current.retrieved_at if current else None if legacy else now,content_hash=hashlib.sha256(e.excerpt.encode()).hexdigest(),evidence_group_id=g,extraction_status=e.kind,metadata_json=json.dumps({"legacy_backfill":legacy})))
            s.flush()
            associations = []
            for index, result in claim_results.items():
                if index < len(d.claims) and e.id in result.evidence_scores:
                    associations.append((index, result.evidence_scores[e.id], result.citations))
            if d.schema_version == 1 and d.claims:
                associations.append((0, e.relevance, d.citations))
            for index, score, citations in associations:
                cite = next((item for item in citations if item.evidence_id == e.id), None)
                start = e.excerpt.find(cite.quote) if cite else -1
                s.merge(ClaimEvidence(
                    claim_id=key(d.id, "claim", str(index)), evidence_id=eid,
                    relevance_score=score, stance="unassessed",
                    supporting_excerpt=cite.quote if start >= 0 else None,
                    excerpt_start=start if start >= 0 else None,
                    excerpt_end=start + len(cite.quote) if start >= 0 else None,
                ))
        if d.stage in TERMINAL:
            verdicts = [(index, result.verdict, result.explanation, result.model)
                        for index, result in claim_results.items() if index < len(d.claims)]
            if d.schema_version == 1 and d.claims:
                verdicts.append((0, d.verdict, d.explanation, d.model))
            for index, label, rationale, model in verdicts:
                s.merge(Verdict(
                    id=key(d.id, "verdict", str(index)), claim_id=key(d.id, "claim", str(index)),
                    label=label, rationale=rationale, model=model,
                    limitations="Provisional assessment with heuristic source grouping and literal citations.",
                ))
            s.merge(Report(investigation_id=d.id,schema_version=d.schema_version,report_json=d.model_dump_json(),created_at=now))
    def save(self,id,data):
        snapshot=Snapshot.model_validate(data)
        with Session(self.engine) as s:
            row=s.get(Investigation,id)
            require_transition(row.current_stage if row else None,snapshot.stage)
            if row is None:
                row=Investigation(id=id,payload=snapshot.model_dump_json(),created=str(time.time()))
                s.add(row);s.flush()
            self._project(s,row,snapshot)
            seq=(s.scalar(select(func.max(JobEvent.sequence_number)).where(JobEvent.investigation_id==id)) or 0)+1
            s.add(JobEvent(investigation_id=id,sequence_number=seq,stage=snapshot.stage,message=snapshot.stage,snapshot=snapshot.model_dump_json(),created_at=utc()))
            s.commit()
    def get(self,id):
        with Session(self.engine) as s:
            row=s.get(Investigation,id)
            return json.loads(row.payload) if row else None
    def active_count(self):
        with Session(self.engine) as s:
            return s.scalar(select(func.count()).select_from(Investigation).where(Investigation.current_stage.not_in(TERMINAL))) or 0
    def history(self):
        with Session(self.engine) as s:
            return [json.loads(r.payload) for r in s.scalars(select(Investigation).order_by(Investigation.created.desc()).limit(50))]
    def events(self,id,after):
        with Session(self.engine) as s:
            return [(r.sequence_number,r.snapshot) for r in s.scalars(select(JobEvent).where(JobEvent.investigation_id==id,JobEvent.sequence_number>after).order_by(JobEvent.sequence_number))]

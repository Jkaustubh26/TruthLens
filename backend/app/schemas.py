"""Stable REST/SSE contracts, with explicit compatibility for existing text jobs."""
from typing import Literal,Annotated
from pydantic import BaseModel,Field,StringConstraints,ConfigDict
from .state import Stage

URL=Annotated[str,StringConstraints(min_length=10,max_length=2048)]
class Context(BaseModel):
    model_config=ConfigDict(extra="forbid")
    region:str=Field("",max_length=100)
    date:str=Field("",max_length=40)
    source:str=Field("",max_length=200)
    language:str=Field("",max_length=20)
    source_platform:str=Field("",max_length=80)
    received_at:str=Field("",max_length=40)
    timezone:str=Field("",max_length=80)
    additional_information:str=Field("",max_length=500)

class LegacyRequest(BaseModel):
    text:str=Field(min_length=3,max_length=1500)
    region:str=Field("",max_length=100)
    date:str=Field("",max_length=40)
    source:str=Field("",max_length=200)
    candidate_urls:list[URL]=Field(default_factory=list,max_length=2)
    language:str=Field("",max_length=20)
    context:Context|None=None

class CreateInvestigation(BaseModel):
    model_config=ConfigDict(extra="forbid")
    input_type:Literal["text"]="text"
    content:str=Field(min_length=3,max_length=1500)
    context:Context=Field(default_factory=Context)
    candidate_urls:list[URL]=Field(default_factory=list,max_length=2)
    def legacy(self):
        return LegacyRequest(text=self.content,region=self.context.region,date=self.context.date,source=self.context.source,language=self.context.language,candidate_urls=self.candidate_urls,context=self.context)

class Accepted(BaseModel):
    investigation_id:str
    id:str
    status:Literal["queued"]="queued"
    stage:Literal["queued"]="queued"

class EvidenceLead(BaseModel):
    id:str
    title:str
    url:str
    excerpt:str
    provider:str
    date:str|None=None
    kind:str
    dependency_group:str
    dependency_reasons:list[str]=Field(default_factory=list)
    relevance:float=Field(ge=0,le=1)
    domain:str|None=None
    canonical_url:str|None=None
    stance:Literal["unassessed"]="unassessed"

class ProviderStatus(BaseModel):
    provider:str
    state:Literal["ok","unavailable"]
    count:int=Field(ge=0)
    elapsed_ms:int=Field(ge=0)
    claim_index:int|None=None
    error:str|None=None

class Citation(BaseModel):
    evidence_id:str
    quote:str
class ContextFinding(Citation):
    dimension:str
    observation:str

class ClaimResult(BaseModel):
    claim_index:int=Field(ge=0,lt=6)
    verdict:Literal["supported","contradicted","mixed","insufficient"]
    explanation:str
    model:str|None=None
    citations:list[Citation]=Field(default_factory=list)
    context_findings:list[ContextFinding]=Field(default_factory=list)
    evidence_scores:dict[str,float]=Field(default_factory=dict)

class Snapshot(BaseModel):
    schema_version:int=1
    id:str
    input:LegacyRequest
    stage:Stage
    claims:list[str]=Field(default_factory=list)
    claim_results:list[ClaimResult]=Field(default_factory=list)
    providers:list[ProviderStatus]=Field(default_factory=list)
    evidence:list[EvidenceLead]=Field(default_factory=list)
    assessment:str
    explanation:str=""
    query:str|None=None
    extractor:str|None=None
    model:str|None=None
    citations:list[Citation]=Field(default_factory=list)
    context_findings:list[ContextFinding]=Field(default_factory=list)
    error_code:str|None=None
    verdict:Literal["supported","contradicted","mixed","insufficient","pending"]="pending"

class ImportRequest(BaseModel):
    url:URL
class ImportResult(BaseModel):
    url:str
    article:str
    note:str


class LinkResult(BaseModel):
    kind: Literal["article", "youtube", "instagram"]
    access: Literal["article_text", "title", "link_only", "unavailable"]
    url: str
    title: str | None = None
    text: str | None = None

"""Shared provider adapter contract; discovery is independent of provider implementation."""
from dataclasses import dataclass
from typing import Protocol,Callable
import httpx

class EvidenceProvider(Protocol):
    name:str
    def search(self,client:httpx.Client,query:str)->list[dict]: ...
@dataclass(frozen=True)
class FunctionProvider:
    name:str
    retrieve:Callable[[httpx.Client,str],list[dict]]
    def search(self,client,query):
        return self.retrieve(client,query)


import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Search, ShieldCheck, History, FlaskConical, ArrowUpRight, Globe, Layers, LoaderCircle, AlertTriangle, MessageSquareText, Image, Video, Link2, CheckCircle2 } from 'lucide-react'
import { Button } from './ui/button'
import { ImageLab } from './ImageLab'
import { VideoLab, VideoResults, type VideoResult } from './VideoLab'
import { UrlLab } from './UrlLab'
import './style.css'
import {API,createText,apiJson} from './services/api'

type Evidence = { id:string; title:string; url:string; excerpt:string; provider:string; date:string|null; kind:string; dependency_group:string; dependency_reasons?:string[]; relevance:number }
type Provider = { provider:string; state:string; count:number; elapsed_ms:number; claim_index?:number|null }
type Citation = { evidence_id:string; quote:string }
type Input = { text:string; region:string; date:string; source:string; language?:string; candidate_urls?:string[] }
type ClaimResult = { claim_index:number; verdict:string; explanation:string; model?:string|null; evidence_scores:Record<string,number>; citations:Citation[]; context_findings:(Citation & { dimension:string; observation:string })[] }
type Result = { id:string; input:Input; stage:string; claims:string[]; claim_results?:ClaimResult[]; providers:Provider[]; evidence:Evidence[]; assessment:string; explanation:string; citations?:Citation[]; model?:string; extractor?:string; context_findings?: (Citation & { dimension:string; observation:string })[] }
type Mode = 'text'|'image'|'video'|'url'
const modes = [{id:'text',label:'Text',icon:MessageSquareText},{id:'image',label:'Image',icon:Image},{id:'video',label:'Video',icon:Video},{id:'url',label:'Check a link',icon:Link2}] as const
const navigation = [{id:'investigate',label:'Investigate',icon:Search},{id:'history',label:'History',icon:History},{id:'lab',label:'Research Lab',icon:FlaskConical}]

function App() {
  const [mode,setMode]=useState<Mode>('text')
  const [text,setText]=useState(''), [region,setRegion]=useState(''), [date,setDate]=useState(''), [source,setSource]=useState(''), [urls,setUrls]=useState('')
  const [r,setR]=useState<Result|null>(null), [id,setId]=useState(''), [tab,setTab]=useState('investigate'), [history,setHistory]=useState<Result[]>([])
  const [videoSource,setVideoSource]=useState('')
  const [videoResult,setVideoResult]=useState<VideoResult|null>(null)
  const [videoResultSource,setVideoResultSource]=useState('')
  const [language,setLanguage]=useState("")
  const [error,setError]=useState(''), [busy,setBusy]=useState(false)
  useEffect(()=>{
    if(!id)return
    const es=new EventSource(API+'/investigations/'+id+'/events')
    es.onmessage=e=>{
      const x=JSON.parse(e.data) as Result
      setR(x)
      if(['complete','failed'].includes(x.stage)){es.close();setBusy(false)}
    }
    es.onerror=()=>{es.close();setBusy(false);setError('Progress connection interrupted. Open History to recover the saved result.')}
    return()=>es.close()
  },[id])
  async function submit(e:React.FormEvent) {
    e.preventDefault();setBusy(true);setR(null);setError('')
    try{
      const accepted=await createText({input_type:'text',content:text,context:{region,date,source,language},candidate_urls:urls.split(/\n/).map(x=>x.trim()).filter(Boolean).slice(0,2)})
      setId(accepted.investigation_id)
      requestAnimationFrame(()=>document.getElementById('report')?.scrollIntoView({behavior:'smooth',block:'start'}))
    }catch{setError('Could not start investigation. Check the local API.');setBusy(false)}
  }
  async function navigate(v:string){
    setTab(v);setError('')
    if(v==='history'||v==='lab'){
      try{
        const rows=await apiJson<Result[]>('/investigations')
        setHistory(rows)
      }catch{setError('Could not load local history.')}
    }
  }
  function review(value:string,url?:string){setText(value);if(url)setSource(url.slice(0,200));setMode('text');window.scrollTo({top:0,behavior:'smooth'})}
  function openHistory(x:Result){setId('');setBusy(false);setR(x);setText(x.input.text);setRegion(x.input.region);setDate(x.input.date);setSource(x.input.source);setLanguage(x.input.language || '');setUrls(x.input.candidate_urls?.join('\n')||'');setMode('text');setTab('investigate')}

  return <div className="shell">
    <aside>
      <div className="brand"><div className="mark"><ShieldCheck size={24}/></div><div>TruthLens<small>Evidence intelligence</small></div></div>
      <div className="navlabel">WORKSPACE</div>
      {navigation.map(({id,label,icon:Icon})=><button key={id} onClick={()=>navigate(id)} aria-current={tab===id?'page':undefined} className={'nav '+(tab===id?'active':'')}><Icon size={18}/>{label}</button>)}
      <div className="sidebottom"><span className="dot"/>Local-first · no paid APIs<br/><small>Baseline 0.1 • Day 0</small></div>
    </aside>
    <main>
      <header><span>WORKSPACE / {tab.toUpperCase()}</span><span className="badge"><span className="dot"/> Local mode</span></header>
      {error&&<p role="alert" className="notice">{error}</p>}
      {tab==='investigate'?<>
        <div className="hero"><span className="eyebrow"><Globe size={15}/> OPEN-SOURCE INVESTIGATION</span><h1>See the evidence.<br/><em>Question the claim.</em></h1><p>Investigate public claims through transparent source discovery, evidence comparison and clear uncertainty.</p></div>
        <div className="mode" aria-label="Input type">
          {modes.map(({id,label,icon:Icon})=><button key={id} aria-pressed={mode===id} className={mode===id?'selected':''} onClick={()=>{setVideoSource('');setMode(id)}}><Icon size={18}/>{label}</button>)}
        </div>
        {mode==='text'?<form className="panel" onSubmit={submit}>
          <h2>New investigation</h2><p className="sub">Start with a factual claim. Additional context helps narrow discovery.</p>
          <label>Claim or message<textarea required minLength={3} maxLength={1500} value={text} onChange={e=>setText(e.target.value)} placeholder="e.g. Chandrayaan-3 landed on the Moon in August 2023." /></label>
          <div className="fields">
            <label>Search language<select value={language} onChange={e=>setLanguage(e.target.value)}><option value="">Auto</option><option value="en">English</option><option value="hi">Hindi</option><option value="mr">Marathi</option></select></label>
            <label>Region<input value={region} onChange={e=>setRegion(e.target.value)} placeholder="India" maxLength={100}/></label>
            <label>Claim date<input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label>
            <label>Original source<input value={source} onChange={e=>setSource(e.target.value)} placeholder="Optional context" maxLength={200}/></label>
          </div>
          <label>Candidate article URLs (optional · up to 2 HTTPS URLs)<textarea rows={2} value={urls} onChange={e=>setUrls(e.target.value)} maxLength={4096} placeholder="Paste manually discovered source URLs, one per line"/></label>
          <div className="action"><small>Search submits public claim terms to free providers. Avoid private details.</small><Button disabled={busy} type="submit">{busy?<LoaderCircle className="animate-spin" size={17}/>:<Search size={17}/>} {busy?'Investigating…':'Investigate claim'}</Button></div>
        </form>:mode==='url'?<UrlLab useText={review} uploadVideo={url=>{setVideoSource(url);setMode('video')}}/>:mode==='image'?<ImageLab useText={(value, ocrLanguage) => { setLanguage(ocrLanguage); review(value) }}/>:<VideoLab result={videoSource === videoResultSource ? videoResult : null} onResult={result=>{setVideoResult(result);setVideoResultSource(result ? videoSource : '')}} useText={value=>review(value,videoResultSource)} openResearch={()=>navigate("lab")}/>}
        {(r||busy)&&<div id="report" aria-live="polite">{r?<Report r={r}/>:<div className="panel"><LoaderCircle className="animate-spin"/> Starting secure investigation…</div>}</div>}
      </>:tab==='history'?<>
        <div className="hero"><span className="eyebrow"><History size={15}/> LOCAL ARCHIVE</span><h1>Investigation history</h1><p>Saved on this device in SQLite.</p></div>
        {history.length===0&&<p className="panel">No saved investigations.</p>}
        {history.map(x=><button className="history panel" key={x.id} onClick={()=>openHistory(x)}><span>{x.input.text}</span><span>{x.stage} · {x.evidence.length} leads <ArrowUpRight size={16}/></span></button>)}
      </>:<>
        <div className="hero"><span className="eyebrow"><FlaskConical size={15}/> EXPERIMENTS & MEASUREMENT</span><h1>Research Lab</h1><p>Review retrieval activity and measurements from your latest video analysis.</p></div>
        {videoResult && <section className="panel">
          <h2>Latest video analysis</h2>
          <p className="sub">Available for this browser session.</p>
          <ul>
            <li>Clip size · {videoResult.metrics.clip_bytes.toLocaleString()} bytes</li>
            <li>Frame extraction · {videoResult.metrics.frame_extraction_ms} ms</li>
            <li>Audio analysis · {videoResult.metrics.audio_analysis_ms} ms</li>
          </ul>
          <VideoResults result={videoResult} useText={value=>{setTab('investigate');review(value,videoResultSource)}}/>
        </section>}
        {history.length?<section className="panel"><h2>Latest investigation metrics</h2><p className="sub">{history[0].input.text}</p><ProviderChart providers={history[0].providers}/><p className="sub">No accuracy estimate is inferred from these timings.</p></section>:<div className="panel">Run an investigation to collect real provider timings.</div>}
      </>}
      <footer>TruthLens surfaces evidence; it does not guarantee factual correctness.</footer>
    </main>
  </div>
}

function ProviderChart({providers}:{providers:Provider[]}){
  const max=Math.max(1,...providers.map(p=>p.elapsed_ms))
  return <div className="providerchart">{providers.map((p,i)=><div key={i}><div className="row"><strong>{p.provider}{p.claim_index != null && ` · Claim ${p.claim_index + 1}`}</strong><span>{p.state} · {p.elapsed_ms} ms · {p.count} leads</span></div><div className="bartrack"><div className={'bar '+(p.state==='ok'?'success':'failure')} style={{width:Math.max(2,p.elapsed_ms/max*100)+'%'}}/></div></div>)}</div>
}
function Report({r}:{r:Result}){
  const steps=['queued','extracting','retrieving','assessing','complete']
  const index=steps.indexOf(r.stage)
  const verdictLabels: Readonly<Record<string, string>> = { supported: 'Supported by sources', contradicted: 'Contradicted by sources', mixed: 'Partly accurate', insufficient: 'Could not verify' }
  const groups=new Set(r.evidence.map(e=>e.dependency_group)).size
  const citation=(c:Citation)=><a className="source-link" href={r.evidence.find(x=>x.id===c.evidence_id)?.url} target="_blank" rel="noopener noreferrer">Source <ArrowUpRight size={12}/></a>
  return <section className="report">
    <div className="panel">
      <div className="row"><h2>Investigation report</h2><span className="badge">{r.stage}</span></div>
      <div className="steps">{steps.map((stage,i)=><div key={stage} className={i<=index?'done':''}>{i<index||r.stage==='complete'?<CheckCircle2 size={16}/>:<span className="stepnumber">{i+1}</span>}{stage}</div>)}</div>
      <div className="notice"><AlertTriangle size={19}/><div><strong>{r.stage === 'complete' && r.claim_results?.length === 1 ? verdictLabels[r.claim_results[0].verdict] ?? r.assessment : r.assessment}</strong><p>{r.explanation||'Waiting for retrieval and ranking.'}</p>{r.model&&<small>Local model: {r.model}</small>}</div></div>
      {!r.claim_results?.length && r.citations?.map((c,i)=><blockquote key={i} className="claim">“{c.quote}” {citation(c)}</blockquote>)}
      {!r.claim_results?.length&&r.context_findings&&r.context_findings.length>0&&<><h3>Provisional context findings</h3>{r.context_findings.map((c,i)=><div className="claim" key={i}><strong>{c.dimension.replaceAll('_',' ')}</strong><p>{c.observation}</p><blockquote>“{c.quote}” {citation(c)}</blockquote></div>)}</>}
      <h3>Claims and verdicts</h3>
      <p className="sub">{r.extractor || "Sentence baseline"}</p>
      {r.claims.map((claim, index) => {
        const result = r.claim_results?.find(item => item.claim_index === index)
        return <div key={index} className="claim">
          <div className="row"><strong>{claim}</strong>{result && <span className="badge">{verdictLabels[result.verdict] ?? result.verdict}</span>}</div>
          {result && <><p>{result.explanation}</p>
            {result.model && <small>Local model {result.model}</small>}
            <details>
              <summary>{Object.keys(result.evidence_scores).length} evidence leads for this claim</summary>
              <ul>{Object.entries(result.evidence_scores).sort((a,b) => b[1] - a[1]).map(([id]) => {
                const item = r.evidence.find(lead => lead.id === id)
                return item && <li key={id}><a className="source-link" href={item.url} target="_blank" rel="noopener noreferrer">{item.title}</a> · {item.kind}</li>
              })}</ul>
            </details>
            {result.citations.map((c, i) => <blockquote key={i}>“{c.quote}” {citation(c)}</blockquote>)}
            {result.context_findings.map((finding, i) => <div key={i}>
              <strong>{finding.dimension.replaceAll('_', ' ')}</strong><p>{finding.observation}</p>
              <blockquote>“{finding.quote}” {citation(finding)}</blockquote>
            </div>)}
          </>}
        </div>
      })}
      <h3>Provider activity</h3><ProviderChart providers={r.providers}/>
    </div>
    <div className="row"><h2>Evidence leads</h2><span className="badge">{r.evidence.length} unique · {groups} heuristic groups</span></div>
    {r.evidence.length===0&&<p className="panel">No leads returned yet. Provider failure or an empty search is not evidence against a claim.</p>}
    {r.evidence.map(e=><article className="panel evidence" key={e.id}>
      <div className="row"><span className="badge">{e.provider} · {e.kind}</span><span className="sub">Search relevance {Math.round(e.relevance*100)}%</span></div>
      <a href={e.url} target="_blank" rel="noopener noreferrer">{e.title}<ArrowUpRight size={16}/></a>
      <p>{e.excerpt?e.excerpt.slice(0,360)+(e.excerpt.length>360?'…':''):'Headline only — article content not retrieved.'}</p>
      {e.excerpt.length>360&&<details><summary>Show retrieved article text</summary><p className="article-text">{e.excerpt}</p></details>}
      <small><Layers size={14}/> Dependency group: {e.dependency_group} {e.dependency_reasons?.length ? `· ${e.dependency_reasons.join(", ")}` : ""} {e.date&&'· '+e.date}</small>
    </article>)}
  </section>
}
createRoot(document.getElementById('root')!).render(<App/>)

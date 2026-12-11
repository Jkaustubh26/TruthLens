import {useState} from 'react'
import {Button} from './ui/button'
export function UrlLab({useText}:{useText:(s:string,url:string)=>void}){
 const [url,setUrl]=useState(''),[article,setArticle]=useState(''),[error,setError]=useState(''),[loading,setLoading]=useState(false)
 async function extract(){setLoading(true);setError('');setArticle('');try{const res=await fetch('/api/v1/import',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});if(!res.ok)throw Error((await res.json()).detail||'Import failed');setArticle((await res.json()).article)}catch(e){setError(e instanceof Error?e.message:'Import failed')}finally{setLoading(false)}}
 return <section className="panel"><h2>Article URL investigation</h2><p className="sub">Import a public HTTPS article, review its text and select a claim to investigate. Access controls, robots and redirects are respected.</p><label>Article URL<input type="url" value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://example.org/article" maxLength={2048}/></label><Button disabled={!url.startsWith('https://')||loading} onClick={extract}>{loading?'Extracting…':'Import article'}</Button>{error&&<p className="notice" role="alert">{error}</p>}{article&&<><h3>Extracted text (edit to select a claim)</h3><textarea value={article} onChange={e=>setArticle(e.target.value)} className="min-h-48"/><Button onClick={()=>useText(article.slice(0,1500),url)}>Review as claim</Button></>}</section>
}


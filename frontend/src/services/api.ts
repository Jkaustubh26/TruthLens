export type CreateTextRequest={input_type:'text';content:string;context:{region:string;date:string;source:string;language:string};candidate_urls:string[]}
export type Accepted={id:string;investigation_id:string;status:'queued';stage:'queued'}
export const API='/api/v1'
export async function apiJson<T>(path:string,init?:RequestInit):Promise<T>{
  const response=await fetch(API+path,init)
  if(!response.ok)throw Error('Local API returned '+response.status)
  return response.json() as Promise<T>
}
export async function createText(request:CreateTextRequest){
  return apiJson<Accepted>('/investigations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)})
}

export type LinkResult = {
  kind: 'article' | 'youtube' | 'instagram'
  access: 'article_text' | 'title' | 'link_only' | 'unavailable'
  url: string
  title: string | null
  text: string | null
}

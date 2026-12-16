import {useState, type FormEvent} from 'react'
import {Button} from './ui/button'
import {API, type LinkResult} from './services/api'

const sourceLabels = {
  article: 'Web page',
  youtube: 'YouTube',
  instagram: 'Instagram Reel',
}
const accessLabels = {
  article_text: 'Article text retrieved.',
  title: 'Public title retrieved. Video, audio, captions and transcript were unavailable for analysis.',
  link_only: 'Reel link recognized. Open it on Instagram to review the caption or footage.',
  unavailable: 'No readable content was retrieved from this link.',
}

export function UrlLab({useText, uploadVideo}: {
  useText: (text: string, url: string) => void
  uploadVideo: (url: string) => void
}) {
  const [url, setUrl] = useState('')
  const [result, setResult] = useState<LinkResult | null>(null)
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function inspect(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setResult(null)
    setDraft('')
    setError('')
    try {
      const response = await fetch(API + '/links/inspect', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({url: url.trim()}),
      })
      const data = await response.json()
      if (!response.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : 'Enter a valid public HTTPS link.')
      }
      const inspected: LinkResult = data
      setResult(inspected)
      setDraft(inspected.text?.slice(0, 1500) ?? '')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not check the link.')
    } finally {
      setLoading(false)
    }
  }

  return <section className="panel">
    <h2>Check a link</h2>
    <p className="sub">Paste a public article, YouTube Short or Instagram Reel.</p>
    <form onSubmit={inspect}>
      <label>Link<input type="url" required value={url} disabled={loading}
        onChange={event => {setUrl(event.target.value); setResult(null); setError('')}}
        placeholder="https://…" maxLength={2048}/></label>
      <Button type="submit" disabled={loading || !url.trim()}>{loading ? 'Checking…' : 'Check link'}</Button>
    </form>
    {error && <p className="notice" role="alert">{error}</p>}
    {result && <div aria-live="polite">
      <h3>{sourceLabels[result.kind]}</h3>
      <p>{accessLabels[result.access]}</p>
      {result.title && <p><strong>{result.title}</strong></p>}
      {result.kind !== 'article' && <p><a className="source-link" href={result.url}
        target="_blank" rel="noopener noreferrer">Open original post</a></p>}
      {result.access !== 'article_text' && <p>
        <Button type="button" onClick={() => uploadVideo(result.url)}>Upload an MP4</Button>
      </p>}
      {result.text && result.text.length > 1500 && <details>
        <summary>Read full retrieved text</summary><p className="article-text">{result.text}</p>
      </details>}
      <label>{result.text ? 'Edit the text to select a claim' : 'Paste a caption, transcript or claim'}
        <textarea value={draft} onChange={event => setDraft(event.target.value)}
          rows={5} maxLength={1500}/>
      </label>
      <Button type="button" disabled={draft.trim().length < 3}
        onClick={() => useText(draft.trim(), result.url)}>Review as claim</Button>
    </div>}
  </section>
}

import { useState } from 'react'
import { Button } from './ui/button'

export type VideoResult = {
  frames: { timestamp_seconds: number; thumbnail: string; phash: string }[]
  transcript: {
    state: string
    text: string
    note: string
    language?: string
    segments?: { start: number; end: number; text: string }[]
  }
  metrics: { frame_extraction_ms: number; audio_analysis_ms: number; clip_bytes: number; sample_window_seconds: number }
  note: string
}

type Props = {
  result: VideoResult | null
  onResult: (result: VideoResult | null) => void
  useText: (text: string) => void
  openResearch: () => void
}

export function VideoLab({ result, onResult, useText, openResearch }: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function analyze() {
    if (!file) return
    setError('')
    onResult(null)
    setLoading(true)
    try {
      if (file.size > 16 * 1024 * 1024) throw Error('Maximum 16 MiB')
      const video = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(String(reader.result).split(',')[1])
        reader.onerror = reject
        reader.readAsDataURL(file)
      })
      const response = await fetch('/api/v1/media/video', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ video }),
      })
      if (!response.ok) throw Error((await response.json()).detail)
      onResult(await response.json())
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  return <section className="panel">
    <h2>Video investigation</h2>
    <p className="sub">Sample up to three frames and transcribe the first 15 seconds with a local speech model. MP4 only, 16 MiB maximum.</p>
    <label>Submitted clip<input type="file" accept="video/mp4" disabled={loading} onChange={e => {
      setFile(e.target.files?.[0] || null)
      onResult(null)
      setError('')
    }}/></label>
    <Button onClick={analyze} disabled={!file || loading}>{loading ? 'Extracting locally…' : 'Analyze video'}</Button>
    {error && <p className="notice" role="alert">{error}</p>}
    {result && <>
      <VideoResults result={result} useText={useText}/>
      <Button onClick={openResearch}>View timings in Research Lab</Button>
    </>}
  </section>
}

export function VideoResults({ result, useText }: { result: VideoResult; useText: (text: string) => void }) {
  return <>
    <h3>Sampled frames</h3>
    <div className="fields">{result.frames.map(frame => <figure key={frame.timestamp_seconds}>
      <img className="rounded-lg" src={frame.thumbnail} alt={`Frame at ${frame.timestamp_seconds} seconds`}/>
      <figcaption className="sub">{frame.timestamp_seconds}s</figcaption>
    </figure>)}</div>
    <h3>Transcript</h3>
    {result.transcript.language && <p className="sub">Detected language · {result.transcript.language}</p>}
    {result.transcript.segments?.length ? <ul>{result.transcript.segments.map((segment, index) => <li key={index}>
      <small>{segment.start}s–{segment.end}s</small> {segment.text}
    </li>)}</ul> : <p>{result.transcript.text || result.transcript.note}</p>}
    {result.transcript.text && <Button onClick={() => useText(result.transcript.text)}>Review transcript as claim</Button>}
    <p className="sub">{result.note}</p>
  </>
}

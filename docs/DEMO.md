# Competition demo — Apollo 11 with a misleading date

The footage shows Neil Armstrong climbing down to the lunar surface during Apollo 11. NASA made and released the restored comparison video. The Commons file page documents the source and its U.S. public-domain status. The following caption is an intentionally incorrect demonstration input. It was written for this demo.

> Neil Armstrong took his first step on the Moon during Apollo 11 in July 1972.

NASA places Armstrong's first step in July 1969. The Smithsonian timeline supplies a second publisher's account of the event. The demo changes the year while retaining the person, mission, and event.

## Run the demo

Start TruthLens with `run.ps1` and the local Whisper and Ollama models available. In another PowerShell window at the project root, use:

```powershell
.\.venv\Scripts\python.exe backend/demo_apollo.py
```

The runner checks the archive's SHA-256, prepares a 15-second MP4 starting at 37 seconds into the restored comparison, uploads the excerpt to the video endpoint, and submits the reviewed caption to the investigation endpoint. It checks each returned quote against the associated retrieved excerpt. It checks that the caption is contradicted, mixed, or unresolved and that exact excerpts from two source groups mention 1969. In the observed end-to-end run, the verdict was unresolved with dated citations. The runner saves the report summary before checking the verdict and citation groups, so a failed verdict check still leaves the observed result.

The local upload clip and the result JSON are in the Git-ignored `.tools/demo` directory. `--prepare-only` creates the upload clip for a browser-led demo.

## Present it in the browser

1. In **Investigate → Video**, upload `apollo11-first-step.mp4` and select **Analyze video**.
2. Show the sampled frames and the transcript segments. The timestamps start at the beginning of the excerpt. Radio static makes the automatic transcript imperfect, so review it before reusing it.
3. Open **Research Lab** to show the measured frame and audio stages, then select **Review transcript as claim** to return to the text editor. Enter the supplied caption as the claim you want to test. Paste the two candidate source URLs below into **Candidate article URLs**, one per line.
4. Select **Investigate claim**. Open the result's citation links to inspect the dates. The archive documents the clip's origin, while the evidence report assesses the caption. TruthLens does not perform automated reverse video identification.

## Sources

- [Original clip and license](https://commons.wikimedia.org/wiki/File:One_Small_Step_-_NASA.webm)
- [NASA Apollo 11 mission overview](https://www.nasa.gov/missions/apollo/apollo-11/apollo-11-mission-overview/)
- [Smithsonian Apollo 11 timeline](https://airandspace.si.edu/explore/stories/apollo-missions/apollo-11-moon-landing/apollo-11-timeline)

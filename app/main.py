from fastapi import FastAPI, HTTPException, Query
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

app = FastAPI(title="YouTube Transcriber", version="1.0.0")
ytt = YouTubeTranscriptApi()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/transcribe")
def transcribe(
    video_id: str = Query(..., description="YouTube video ID"),
    lang: str = Query("en", description="Language code"),
):
    try:
        transcript = ytt.fetch(video_id, languages=[lang])
    except TranscriptsDisabled:
        raise HTTPException(status_code=422, detail="Transcripts are disabled for this video.")
    except NoTranscriptFound:
        raise HTTPException(
            status_code=404,
            detail=f"No transcript found for language '{lang}'.",
        )
    except VideoUnavailable:
        raise HTTPException(status_code=404, detail="Video not found.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    segments = [
        {"text": s.text, "start": s.start, "duration": s.duration}
        for s in transcript.snippets
    ]
    full_text = " ".join(s.text for s in transcript.snippets)

    return {
        "video_id": video_id,
        "language": lang,
        "segments": segments,
        "full_text": full_text,
    }

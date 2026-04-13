from fastapi import FastAPI, HTTPException, Query
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    AgeRestricted,
    InvalidVideoId,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    VideoUnavailable,
    VideoUnplayable,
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
    except InvalidVideoId:
        raise HTTPException(status_code=400, detail="Invalid video ID.")
    except TranscriptsDisabled:
        raise HTTPException(status_code=422, detail="Transcripts are disabled for this video.")
    except NoTranscriptFound:
        raise HTTPException(
            status_code=404,
            detail=f"No transcript found for language '{lang}'.",
        )
    except (VideoUnavailable, VideoUnplayable):
        raise HTTPException(status_code=404, detail="Video not found or not playable.")
    except AgeRestricted:
        raise HTTPException(status_code=403, detail="Video is age-restricted.")
    except RequestBlocked:
        raise HTTPException(status_code=403, detail="Request was blocked by YouTube.")
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not retrieve transcript: {type(exc).__name__}")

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

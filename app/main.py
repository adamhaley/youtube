import json
import subprocess
import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="YouTube Transcriber", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/transcribe")
def transcribe(
    video_id: str = Query(..., description="YouTube video ID"),
    lang: str = Query("en", description="Language code"),
):
    url = f"https://www.youtube.com/watch?v={video_id}"

    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [
                "yt-dlp",
                "--skip-download",
                "--write-subs",
                "--write-auto-subs",
                "--sub-langs", lang,
                "--sub-format", "json3",
                "--output", f"{tmp}/%(id)s",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            stderr = result.stderr.lower()
            if "private video" in stderr or "sign in" in stderr:
                raise HTTPException(status_code=403, detail="Video is private or requires authentication.")
            if "not available" in stderr or "unavailable" in stderr:
                raise HTTPException(status_code=404, detail="Video not found or unavailable.")
            raise HTTPException(status_code=422, detail=f"yt-dlp error: {result.stderr.strip()[:200]}")

        sub_files = list(Path(tmp).glob(f"*.{lang}*.json3"))
        if not sub_files:
            raise HTTPException(status_code=404, detail=f"No subtitles found for language '{lang}'.")

        raw = json.loads(sub_files[0].read_text())

    segments = [
        {
            "text": event["segs"][0]["utf8"].strip() if event.get("segs") else "",
            "start": event.get("tStartMs", 0) / 1000,
            "duration": event.get("dDurationMs", 0) / 1000,
        }
        for event in raw.get("events", [])
        if event.get("segs")
    ]
    segments = [s for s in segments if s["text"]]
    full_text = " ".join(s["text"] for s in segments)

    return {
        "video_id": video_id,
        "language": lang,
        "segments": segments,
        "full_text": full_text,
    }

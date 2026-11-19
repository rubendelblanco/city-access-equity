"""API: only for interactive work (scenarios and optimization). See D10."""

from fastapi import FastAPI

app = FastAPI(title="City Resources API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Check that the API is up."""
    return {"status": "ok"}

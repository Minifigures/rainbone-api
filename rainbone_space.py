"""Rainbone API on a free Render web service (replaces the Vultr Compute + Object Storage setup).

The FastAPI app is the unchanged backend from the Rainbone repository. Object storage is replaced by
an in-process S3 emulator (moto) seeded at start-up with a copy of the old bucket's bone meshes and
lesion-progression frames, so the existing boto3 code keeps working. Browsers fetch the pre-signed
bone URLs from this service, which serves them from the same emulator.
"""
from __future__ import annotations

import mimetypes
import os
import sys
from pathlib import Path

PORT = int(os.environ.get("PORT", "10000"))
# Render sets RENDER_EXTERNAL_URL; PUBLIC_URL can override it anywhere else.
PUBLIC_URL = (os.environ.get("PUBLIC_URL") or os.environ.get("RENDER_EXTERNAL_URL")
              or f"http://localhost:{PORT}").rstrip("/")
BUCKET = os.environ.get("VULTR_S3_BUCKET", "rainbowbone-bones")
SEED_DIR = Path(os.environ.get("SEED_DIR", "/app/seed"))
BACKEND_DIR = Path(os.environ.get("BACKEND_DIR", "/app/repo/backend"))

os.environ.setdefault("VULTR_S3_ENDPOINT", PUBLIC_URL)
os.environ.setdefault("VULTR_S3_BUCKET", BUCKET)
os.environ.setdefault("VULTR_S3_ACCESS_KEY", "space")
os.environ.setdefault("VULTR_S3_SECRET_KEY", "space")
os.environ.setdefault("VULTR_BUCKET_PATH", f"{BUCKET}/therapy")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ["MOTO_S3_CUSTOM_ENDPOINTS"] = PUBLIC_URL
# Keep emulated objects on temporary disk instead of RAM (the free tier has 512 MB).
os.environ.setdefault("MOTO_S3_DEFAULT_KEY_BUFFER_SIZE", str(256 * 1024))

from moto import mock_aws  # noqa: E402

_mock = mock_aws()
_mock.start()

import boto3  # noqa: E402
from botocore.config import Config  # noqa: E402

_s3 = boto3.client("s3", endpoint_url=PUBLIC_URL, region_name="us-east-1",
                   aws_access_key_id="space", aws_secret_access_key="space",
                   config=Config(s3={"addressing_style": "path"}))
_s3.create_bucket(Bucket=BUCKET)
_count = 0
for path in sorted(SEED_DIR.rglob("*")):
    if path.is_file():
        key = path.relative_to(SEED_DIR).as_posix()
        ctype = "application/xml" if key.endswith(".vtp") else (
            "application/gzip" if key.endswith(".gz") else mimetypes.guess_type(key)[0] or "application/octet-stream")
        _s3.put_object(Bucket=BUCKET, Key=key, Body=path.read_bytes(), ContentType=ctype)
        _count += 1
print(f"seeded {_count} objects into the in-process bucket", flush=True)

sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)
import main  # noqa: E402

from fastapi import HTTPException, Response  # noqa: E402

app = main.app


@app.get(f"/{BUCKET}/{{key:path}}", include_in_schema=False)
def bucket_object(key: str) -> Response:
    """Serve a pre-signed bone file URL from the emulated bucket (the signature is not checked here)."""
    if not key.startswith("ctpelvic1k/"):
        raise HTTPException(status_code=404)
    try:
        obj = _s3.get_object(Bucket=BUCKET, Key=key)
    except _s3.exceptions.NoSuchKey:
        raise HTTPException(status_code=404) from None
    return Response(obj["Body"].read(), media_type=obj.get("ContentType") or "application/octet-stream",
                    headers={"Cache-Control": "public, max-age=3600"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)

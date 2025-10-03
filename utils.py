import os, hashlib 
from datetime import datetime
from zoneinfo import ZoneInfo
from minio import Minio
from dotenv import load_dotenv

load_dotenv()
def get_minio_client():
    endpoint   = os.environ.get("MINIO_ENDPOINT")
    access_key = os.environ.get("MINIO_ACCESS_KEY")
    secret_key = os.environ.get("MINIO_SECRET_KEY")

    if not access_key or not secret_key:
        raise RuntimeError("Can't find minio_key in env")
    secure = endpoint.startswith("https://")
    host   = endpoint.replace("http://", "").replace("https://", "")
    return Minio(host, access_key=access_key, secret_key=secret_key, secure=secure)

def download_minio_object(minio_client: Minio, bucket: str, key: str, local_path: str):
    minio_client.fget_object(bucket, key, local_path)

def upload_minio_object(minio_client: Minio, bucket: str, key: str, local_path: str, content_type: str = "application/jsonl"):

    found = minio_client.bucket_exists(bucket)
    if not found:
        minio_client.make_bucket(bucket)
    minio_client.fput_object(bucket, key, local_path, content_type=content_type)

def checksum_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def now_thai() -> str:
    return datetime.now(ZoneInfo("Asia/Bangkok")).replace(microsecond=0).isoformat()

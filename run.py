import os
import argparse
import subprocess

def run_pipeline(bucket: str, src_key: str, limit: int | None = None,
                 allowed_status: str = "cleaned", min_chars: int = 1):
    base = src_key.replace("raw/", "")             
    parent = os.path.dirname(base)                     
    fname  = os.path.basename(src_key).replace(".jsonl", "") 

    out_clean_key = f"sukie/{parent}/{fname}.cleaned.jsonl"
    out_clean_log = f"meta/preprocessing_logs/{parent}/{fname}.cleaned.log.jsonl"

    out_valid_key = f"validated/{parent}/{fname}.validated.jsonl"
    out_valid_log = f"meta/validation_logs/{parent}/{fname}.validated.log.jsonl"

    cmd_clean = [
        "python", "minio_cleaner.py",
        "--bucket", bucket,
        "--src-key", src_key,
        "--out-clean-key", out_clean_key,
        "--out-logs-key", out_clean_log,
        "--dataset-name", fname,  
    ]
    if limit is not None:
        cmd_clean += ["--limit", str(limit)]

    print(">>> Running minio_cleaner...")
    subprocess.run(cmd_clean, check=True)

    cmd_validate = [
        "python", "validate.py",
        "--bucket", bucket,
        "--src-cleaned-key", out_clean_key,
        "--out-validated-key", out_valid_key,
        "--out-logs-key", out_valid_log,
        "--allowed-status", allowed_status,  # โดยปกติ 'cleaned'
        "--min-chars", str(min_chars),       # ดีฟอลต์ 1 (ตามสคริปต์ของคุณ)
    ]
    if limit is not None:
        cmd_validate += ["--limit", str(limit)]
    print(">>> Running validate.py...")
    subprocess.run(cmd_validate, check=True)
    cmd_mapping = [
        "python", "mapper.py",
        "--bucket", bucket,
        "--dataset", fname,  # สมมติ dataset ชื่อเดียวกับไฟล์ เช่น criminal.jsonl → criminal
        "--cleaned-key", out_valid_key,                        # ให้ค่าจาก CSV ทับค่า url ใน metadata ถ้ามี
    ]
    print(">>> Running mapping.py...")
    subprocess.run(cmd_mapping , check=True)
    print("✓ Done")
    print("   cleaned:   s3://{}/{}".format(bucket, out_clean_key))
    print("   cleanlog:  s3://{}/{}".format(bucket, out_clean_log))
    print("   validated: s3://{}/{}".format(bucket, out_valid_key))
    print("   valdlog:   s3://{}/{}".format(bucket, out_valid_log))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    # p.add_argument("--bucket", required=True)
    p.add_argument("--bucket", default="ai-datasets")
    p.add_argument("--src-key", required=True, help="raw/.../file.jsonl")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--allowed-status", default="cleaned")
    p.add_argument("--min-chars", type=int, default=1)
    args = p.parse_args()

    run_pipeline(
        bucket=args.bucket,
        src_key=args.src_key,
        #src_key ="raw/nectec/criminal/criminal.jsonl",  # เปลี่ยนเป็นคีย์ที่ต้องการ
        limit=args.limit,
        allowed_status=args.allowed_status,
        min_chars=args.min_chars,
    )

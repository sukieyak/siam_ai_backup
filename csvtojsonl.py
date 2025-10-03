import os, csv, json, argparse, tempfile
from minio import Minio

def get_minio_client():
    endpoint   = os.environ.get("MINIO_ENDPOINT", "http://127.0.0.1:9000")
    access_key = os.environ.get("MINIO_ACCESS_KEY", "minio")
    secret_key = os.environ.get("MINIO_SECRET_KEY", "minio123")
    secure = endpoint.startswith("https://")
    host   = endpoint.replace("http://","").replace("https://","")
    return Minio(host, access_key=access_key, secret_key=secret_key, secure=secure)

def ensure_bucket(minio_client, bucket):
    if not minio_client.bucket_exists(bucket):
        minio_client.make_bucket(bucket)

def main():
    p = argparse.ArgumentParser("CSV → JSONL (for SiamAI pipeline)")
    p.add_argument("--bucket", required=True)
    p.add_argument("--src-key", required=True, help="ที่อยู่ csv ใน MinIO")
    p.add_argument("--out-jsonl-key", required=True, help="ที่อยู่ jsonl ปลายทางใน MinIO")
    p.add_argument("--text-col", required=True, help="ชื่อคอลัมน์ใน CSV ที่จะเอามาเป็น field 'text'")
    p.add_argument("--id-col", default=None, help="คอลัมน์ id (ไม่บังคับ)")
    p.add_argument("--filename-col", default=None, help="ถ้ามี ให้ map เป็น 'filename'")
    p.add_argument("--source", default="", help="ค่าคงที่ของ 'source' ถ้าต้องการ")
    args = p.parse_args()

    mc = get_minio_client()
    ensure_bucket(mc, args.bucket)

    with tempfile.TemporaryDirectory() as td:
        local_csv = os.path.join(td, "src.csv")
        local_jsonl = os.path.join(td, "out.jsonl")

        # ดาวน์โหลด CSV ลงเครื่องชั่วคราว
        mc.fget_object(args.bucket, args.src_key, local_csv)

        # อ่าน CSV แล้วเขียน JSONL แถวต่อแถว
        with open(local_csv, newline="", encoding="utf-8-sig") as fi, \
             open(local_jsonl, "w", encoding="utf-8") as fo:

            reader = csv.DictReader(fi)
            # ตรวจว่ามี text-col จริง
            if args.text_col not in (reader.fieldnames or []):
                raise RuntimeError(f"ไม่พบคอลัมน์ '{args.text_col}' ใน CSV: {reader.fieldnames}")

            for row in reader:
                text = (row.get(args.text_col) or "").strip()
                if not text:
                    continue  # ข้ามแถวว่าง

                obj = {"text": text}

                # เสริมฟิลด์ที่ pipeline ชอบใช้
                if args.id_col and args.id_col in row:
                    obj["id"] = str(row.get(args.id_col)).strip()

                if args.filename_col and args.filename_col in row:
                    obj["filename"] = str(row.get(args.filename_col)).strip()

                if args.source:
                    obj["source"] = args.source

                fo.write(json.dumps(obj, ensure_ascii=False) + "\n")

        # อัปโหลด JSONL กลับ MinIO
        mc.fput_object(args.bucket, args.out_jsonl_key, local_jsonl, content_type="application/jsonl")

if __name__ == "__main__":
    main()

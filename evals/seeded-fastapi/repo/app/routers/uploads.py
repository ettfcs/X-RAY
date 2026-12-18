import uuid

import boto3
from fastapi import APIRouter, UploadFile

router = APIRouter()
s3 = boto3.client("s3")


@router.post("/label")
async def upload_label(file: UploadFile):
    key = f"labels/{uuid.uuid4()}-{file.filename}"
    s3.upload_fileobj(file.file, "parcel-labels", key)
    return {"key": key}

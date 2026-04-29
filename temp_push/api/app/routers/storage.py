"""
Storage Router - File management and cloud storage
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import aiofiles
import os

from app.core.auth import get_current_user
from app.core.config import settings

router = APIRouter()

MAX_FILE_SIZE = settings.MAX_FILE_SIZE  # 100MB


class FileInfo(BaseModel):
    id: str
    name: str
    size: int
    type: str
    created_at: datetime
    url: str


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user),
):
    """
    Upload a file to cloud storage.
    """
    if file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large")

    # Create user directory
    user_dir = os.path.join(settings.STORAGE_PATH, user_id)
    os.makedirs(user_dir, exist_ok=True)

    # Generate unique filename
    import uuid
    file_id = str(uuid.uuid4())
    file_path = os.path.join(user_dir, f"{file_id}_{file.filename}")

    # Save file
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    return {
        "id": file_id,
        "name": file.filename,
        "size": len(content),
        "type": file.content_type,
        "url": f"/api/v1/storage/files/{file_id}",
    }


@router.get("/files", response_model=List[FileInfo])
async def list_files(user_id: str = Depends(get_current_user)):
    """
    List user's stored files.
    """
    user_dir = os.path.join(settings.STORAGE_PATH, user_id)
    if not os.path.exists(user_dir):
        return []

    files = []
    for filename in os.listdir(user_dir):
        file_path = os.path.join(user_dir, filename)
        if os.path.isfile(file_path):
            stat = os.stat(file_path)
            files.append(FileInfo(
                id=filename.split("_")[0] if "_" in filename else filename,
                name=filename.split("_", 1)[1] if "_" in filename else filename,
                size=stat.st_size,
                type="application/octet-stream",
                created_at=datetime.fromtimestamp(stat.st_ctime),
                url=f"/api/v1/storage/files/{filename}",
            ))

    return files


@router.get("/files/{file_id}")
async def download_file(
    file_id: str,
    user_id: str = Depends(get_current_user),
):
    """
    Download a file.
    """
    user_dir = os.path.join(settings.STORAGE_PATH, user_id)

    # Find file
    for filename in os.listdir(user_dir):
        if filename.startswith(file_id):
            return FileResponse(
                path=os.path.join(user_dir, filename),
                filename=filename.split("_", 1)[1],
            )

    raise HTTPException(status_code=404, detail="File not found")


@router.delete("/files/{file_id}")
async def delete_file(
    file_id: str,
    user_id: str = Depends(get_current_user),
):
    """
    Delete a file.
    """
    user_dir = os.path.join(settings.STORAGE_PATH, user_id)

    for filename in os.listdir(user_dir):
        if filename.startswith(file_id):
            os.remove(os.path.join(user_dir, filename))
            return {"status": "deleted"}

    raise HTTPException(status_code=404, detail="File not found")

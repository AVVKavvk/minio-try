import io
from datetime import timedelta
from fastapi.responses import RedirectResponse
from fastapi import UploadFile, File, FastAPI,HTTPException
from minio import Minio


app = FastAPI()

minio_client = Minio(endpoint="localhost:9000", access_key="admin",secret_key="password123", secure=False)

BUCKET_NAME = "pdfs"

@app.on_event("startup")
def startup_event():
    if not minio_client.bucket_exists(BUCKET_NAME):
        minio_client.make_bucket(BUCKET_NAME)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDF files are allowed.")
    
    try:
        file_data = await file.read()
        file_size = len(file_data)
        file_stream = io.BytesIO(file_data)
        
        minio_client.put_object(BUCKET_NAME,file.filename,data=file_stream, length=file_size,content_type=file.content_type)
        
        url = minio_client.presigned_get_object(BUCKET_NAME, file.filename, expires=timedelta(hours=1))
        return {
            "filename": file.filename,
            "url": url,
            "message": "Upload successful! Open the URL to view in browser."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/view/{filename}")
def view_pdf(filename: str):
    """Convenience endpoint to redirect straight to the PDF"""
    try:
        url = minio_client.presigned_get_object(BUCKET_NAME, filename)
        return RedirectResponse(url)
    except Exception:
        raise HTTPException(status_code=404, detail="File not found")

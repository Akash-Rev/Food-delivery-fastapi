import cloudinary
import cloudinary.uploader
from app.core.config import config
from fastapi import HTTPException, UploadFile

# Configure once here — import this module wherever uploads are needed
cloudinary.config(
    cloud_name = config.CLOUDINARY_CLOUD_NAME,
    api_key    = config.CLOUDINARY_API_KEY,
    api_secret = config.CLOUDINARY_API_SECRET
)

# Allowed file types
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DOC_TYPES   = {"image/jpeg", "image/png", "application/pdf"}

# Max sizes
MAX_IMAGE_SIZE = 2 * 1024 * 1024   # 2MB
MAX_DOC_SIZE   = 5 * 1024 * 1024   # 5MB


async def upload_image(file: UploadFile, folder: str) -> str:
    """Upload a dish/restaurant image. Returns Cloudinary URL."""

    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG, and WEBP images are allowed"
        )

    contents = await file.read()

    if len(contents) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image size must be under 2MB"
        )

    result = cloudinary.uploader.upload(
        contents,
        folder          = folder,
        resource_type   = "image",
        transformation  = [{"width": 800, "crop": "limit"}]  # auto resize
    )

    return result["secure_url"]


async def upload_document(file: UploadFile, folder: str) -> str:
    """Upload license or ID document. Returns Cloudinary URL."""

    if file.content_type not in ALLOWED_DOC_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG, and PDF files are allowed"
        )

    contents = await file.read()

    if len(contents) > MAX_DOC_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Document size must be under 5MB"
        )

    result = cloudinary.uploader.upload(
        contents,
        folder        = folder,
        resource_type = "auto"   # handles both image and pdf
    )

    return result["secure_url"]


async def upload_review_photos(files: list[UploadFile], folder: str) -> list[str]:
    """Upload multiple review photos. Returns list of URLs."""

    if len(files) > 3:
        raise HTTPException(
            status_code=400,
            detail="Maximum 3 photos allowed per review"
        )

    urls = []
    for file in files:
        url = await upload_image(file, folder)
        urls.append(url)

    return urls
import base64
import io

from PIL import Image
import PyPDF2

MAX_IMAGE_DIMENSION = 1280
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB guard for 512MB Render/Railway containers
MAX_PDF_PAGES = 30
MAX_PDF_CHARS = 24000


def process_uploaded_file(content: bytes, file_ext: str):
    """Extract bounded PDF text or fast-draft/downscale and JPEG-encode medical images."""
    if file_ext == '.pdf':
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
        parts = []
        total_len = 0
        for page in pdf_reader.pages[:MAX_PDF_PAGES]:
            text = page.extract_text() or ""
            parts.append(text)
            total_len += len(text)
            if total_len >= MAX_PDF_CHARS:
                break
        return 'pdf', "".join(parts)[:MAX_PDF_CHARS]

    if file_ext in ('.png', '.jpg', '.jpeg'):
        image = Image.open(io.BytesIO(content))
        if image.format == "JPEG" and max(image.size) > MAX_IMAGE_DIMENSION:
            image.draft("RGB", (MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION))
        if max(image.size) > MAX_IMAGE_DIMENSION:
            image.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.BILINEAR)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        buffered = io.BytesIO()
        image.save(buffered, format="JPEG", quality=82)
        encoded_image = base64.b64encode(buffered.getvalue()).decode('utf-8')
        return 'image', encoded_image

    raise ValueError("Unsupported file format")

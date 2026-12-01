"""
Image Pipeline — Extract meaning from images using multiple OCR strategies.
Priority: Google AI Mode (optional) -> pytesseract -> easyocr -> enhanced PIL analysis.
"""

import logging
import os

from langchain_core.documents import Document

from config.settings import CONTENT_TYPE_IMAGE

logger = logging.getLogger(__name__)


class ImagePipeline:
    """Processes extracted images into text descriptions stored as Documents."""

    def __init__(self, api_key=""):
        self.api_key = api_key
        self._easyocr_reader = None

    def process(self, image_paths, source_file="unknown"):
        """
        Process image paths into LangChain Documents.

        Uses multiple OCR strategies with fallbacks:
        0. Google AI Mode via SearchAPI (when SEARCHAPI_KEY is configured)
        1. pytesseract (if installed with Tesseract binary)
        2. easyocr (pure Python, no external binary needed)
        3. Enhanced PIL analysis (always produces descriptive metadata)
        """
        if not image_paths:
            return []

        documents = []

        for img_info in image_paths:
            img_path = img_info["path"]
            page_num = img_info["page"]

            if not os.path.exists(img_path):
                logger.warning("Image file not found: %s", img_path)
                continue

            extracted_text = ""
            method = "none"

            if self.api_key:
                try:
                    text = self._try_google_ai_mode(img_path)
                    if self._is_useful_text(text):
                        extracted_text = text
                        method = "google_ai_mode"
                        logger.info("Processed image with Google AI Mode: %s", img_path)
                except Exception as exc:
                    logger.warning("Google AI Mode failed: %s", exc)

            if not self._is_useful_text(extracted_text):
                try:
                    text = self._try_pytesseract(img_path)
                    if self._is_useful_text(text):
                        extracted_text = text
                        method = "pytesseract"
                except Exception as exc:
                    logger.debug("pytesseract failed: %s", exc)

            if not self._is_useful_text(extracted_text):
                try:
                    text = self._try_easyocr(img_path)
                    if self._is_useful_text(text):
                        extracted_text = text
                        method = "easyocr"
                except Exception as exc:
                    logger.debug("easyocr failed: %s", exc)

            if not self._is_useful_text(extracted_text):
                extracted_text = self._enhanced_pil_analysis(img_path)
                method = "pil_analysis"

            img_name = os.path.basename(img_path)
            full_text = (
                f"[Image: {img_name} from {source_file}, page {page_num}]\n"
                f"{extracted_text.strip()}"
            )

            documents.append(
                Document(
                    page_content=full_text,
                    metadata={
                        "source": source_file,
                        "page": page_num,
                        "content_type": CONTENT_TYPE_IMAGE,
                        "chunk_index": 0,
                        "extraction_method": method,
                        "image_path": img_path,
                    },
                )
            )

        logger.info(
            "Image pipeline produced %s chunks from %s images",
            len(documents),
            len(image_paths),
        )
        return documents

    @staticmethod
    def _is_useful_text(text):
        """Check if extracted text is actually useful (not empty or an error message)."""
        if not text or not text.strip():
            return False
        useless = (
            "no text detected",
            "ocr not available",
            "ocr failed",
            "image processing failed",
            "could not be processed",
            "image file present but",
        )
        lower = text.strip().lower()
        return not any(u in lower for u in useless) and len(text.strip()) > 10

    @staticmethod
    def _try_pytesseract(image_path):
        """Try OCR with pytesseract."""
        import pytesseract
        from PIL import Image

        with Image.open(image_path) as img:
            gray = img.convert("L") if img.mode != "L" else img
            text = pytesseract.image_to_string(gray, config="--oem 3 --psm 6")
        return text.strip()

    def _try_easyocr(self, image_path):
        """Try OCR with easyocr (no external binary needed)."""
        try:
            import easyocr
        except ImportError:
            return ""

        if self._easyocr_reader is None:
            try:
                self._easyocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            except Exception as exc:
                logger.warning("easyocr Reader init failed: %s", exc)
                return ""

        results = self._easyocr_reader.readtext(image_path)
        texts = [r[1] for r in results if len(r) > 2 and r[2] > 0.3]
        return "\n".join(texts)

    def _enhanced_pil_analysis(self, image_path):
        """Enhanced image analysis using PIL — describes size, colors, and content hints."""
        try:
            from PIL import Image

            with Image.open(image_path) as img:
                w, h = img.size
                mode = img.mode
                fmt = img.format or "Unknown"
                aspect = w / h if h > 0 else 1
                color_info = self._analyze_colors(img)

            parts = [
                f"Image dimensions: {w}x{h} pixels ({fmt} format, {mode} color mode)."
            ]

            if aspect > 2.5 or aspect < 0.4:
                parts.append("This appears to be a banner or header/footer image.")
            elif w < 100 and h < 100:
                parts.append("This is a small icon or logo image.")
            elif abs(aspect - 1) < 0.2:
                parts.append("This is roughly square, possibly a photo, chart, or diagram.")
            else:
                parts.append(
                    "This is a standard-sized image, possibly a chart, screenshot, or illustration."
                )

            if color_info:
                parts.append(f"Color analysis: {color_info}")

            if mode in ("1", "L"):
                parts.append(
                    "This is a grayscale/monochrome image, likely containing text or line drawings."
                )

            return " ".join(parts)
        except Exception as exc:
            ext = os.path.splitext(image_path)[1].lstrip(".").upper() or "binary"
            return f"Image asset present on this page ({ext} format; preview metadata unavailable: {exc})."

    @staticmethod
    def _analyze_colors(img):
        """Analyze dominant colors in the image."""
        try:
            small = img.copy()
            small.thumbnail((50, 50))
            small = small.convert("RGB")
            pixels = list(small.getdata())
            if not pixels:
                return ""

            avg_r = sum(p[0] for p in pixels) // len(pixels)
            avg_g = sum(p[1] for p in pixels) // len(pixels)
            avg_b = sum(p[2] for p in pixels) // len(pixels)
            brightness = (avg_r + avg_g + avg_b) / 3

            if brightness > 230:
                return "Predominantly white/light background (likely a document or chart with white background)."
            if brightness < 50:
                return "Predominantly dark image."
            if max(avg_r, avg_g, avg_b) - min(avg_r, avg_g, avg_b) > 80:
                return f"Colorful image with dominant tones (RGB avg: {avg_r},{avg_g},{avg_b})."
            return f"Neutral-toned image (RGB avg: {avg_r},{avg_g},{avg_b})."
        except Exception:
            return ""

    @staticmethod
    def _upload_to_tmpfiles(image_path):
        """Upload an image to temporary public storage and return a direct URL for SearchAPI."""
        import requests

        upstream_error = None
        try:
            with open(image_path, "rb") as f:
                response = requests.post(
                    "https://tmpfiles.org/api/v1/upload", files={"file": f}, timeout=15
                )
            response.raise_for_status()
            data = response.json()
            if "data" in data and "url" in data["data"]:
                return data["data"]["url"].replace("tmpfiles.org/", "tmpfiles.org/dl/")
        except Exception as exc:
            upstream_error = exc

        try:
            with open(image_path, "rb") as f:
                response = requests.post(
                    "https://catbox.moe/user/api.php",
                    data={"reqtype": "fileupload"},
                    files={"fileToUpload": f},
                    timeout=15,
                )
            response.raise_for_status()
            return response.text.strip()
        except Exception as exc:
            logger.error("Image upload fallback failed: %s (primary error: %s)", exc, upstream_error)
            return None

    def _try_google_ai_mode(self, image_path):
        """Use SearchAPI Google AI Mode to extract deep meaning from an image."""
        import time
        import requests

        public_url = self._upload_to_tmpfiles(image_path)
        if not public_url:
            raise RuntimeError("Could not generate public URL for image.")

        url = "https://www.searchapi.io/api/v1/search"
        params = {
            "engine": "google_ai_mode",
            "q": (
                "Analyze this image in deep detail. If it is a diagram, chart, or flowchart, "
                "extract all text, arrows, and explain the relationships and feedback loops completely."
            ),
            "url": public_url,
            "api_key": self.api_key,
        }
        time.sleep(2)
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        if data.get("markdown"):
            return data["markdown"]
        if "text_blocks" in data:
            return "\n\n".join(b.get("answer", "") for b in data["text_blocks"] if "answer" in b)
        return ""

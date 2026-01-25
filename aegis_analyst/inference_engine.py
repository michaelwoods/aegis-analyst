import base64
import logging
from io import BytesIO

import requests

from aegis_analyst.config import OllamaConfig

logger = logging.getLogger(__name__)


class InferenceEngine:
    def __init__(self, config: OllamaConfig):
        self.config = config
        self.url = f"{config.url.rstrip('/')}/api/generate"

    def analyze(self, snapshots: list[bytes], prompt: str) -> str:
        """
        Analyze one or more snapshots using Ollama vision model.
        """
        valid_snapshots = []
        for s in snapshots:
            if not s:
                continue
            # Validate image format using magic bytes to prevent Ollama crashes (SIGSEGV).
            # We accept:
            # - JPEG: Starts with b'\xff\xd8'
            # - PNG:  Starts with b'\x89PNG'
            # - WebP: Starts with b'RIFF' (Frigate thumbnails are often WebP)
            if len(s) > 4 and (
                s.startswith(b"\xff\xd8")
                or s.startswith(b"\x89PNG")
                or s.startswith(b"RIFF")
            ):
                # If it's WebP (RIFF), convert to JPEG for compatibility
                if s.startswith(b"RIFF"):
                    try:
                        from PIL import Image

                        with Image.open(BytesIO(s)) as img:
                            with BytesIO() as output:
                                img.convert("RGB").save(output, format="JPEG")
                                s = output.getvalue()
                    except ImportError:
                        logger.error(
                            "Pillow (PIL) is not installed. WebP conversion skipped. "
                            "Ensure 'pillow' is in requirements.txt and system dependencies exist."
                        )
                    except Exception as e:
                        logger.warning(
                            f"Failed to convert WebP to JPEG: {e}. Sending original bytes."
                        )

                valid_snapshots.append(s)
            else:
                # Log the first 20 bytes to help debug new formats or error messages (e.g. HTML/JSON)
                # returned by the upstream server instead of an image.
                logger.warning(
                    f"Skipping invalid image data (len={len(s)} bytes). "
                    f"Header: {s[:20]!r}"
                )

        if not valid_snapshots:
            return "No valid snapshots provided."

        images_b64 = [base64.b64encode(s).decode("utf-8") for s in valid_snapshots]

        payload = {
            "model": self.config.vision_model,
            "prompt": prompt,
            "images": images_b64,
            "stream": False,
        }

        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json().get("response", "No description generated.")
        except requests.RequestException as e:
            print(
                f"Primary model {self.config.vision_model} failed: {e}. Attempting fallback..."
            )
            return self._fallback_analyze(images_b64, prompt)

    def _fallback_analyze(self, images_b64: list[str], prompt: str) -> str:
        payload = {
            "model": self.config.fallback_model,
            "prompt": prompt,
            "images": images_b64,
            "stream": False,
        }
        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json().get("response", "No description generated.")
        except requests.RequestException as e:
            return f"Error: Both primary and fallback models failed. {e}"

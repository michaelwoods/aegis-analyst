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
            if not s or len(s) < 10:
                continue

            # Validate image format using magic bytes to prevent Ollama crashes (SIGSEGV).
            is_valid = False
            fmt = "unknown"

            if s.startswith(b"\xff\xd8"):
                is_valid = True
                fmt = "JPEG"
            elif s.startswith(b"\x89PNG"):
                is_valid = True
                fmt = "PNG"
            elif s.startswith(b"RIFF") and b"WEBP" in s[8:16]:
                is_valid = True
                fmt = "WebP"

            if is_valid:
                # If it's WebP, convert to JPEG for maximum compatibility with all VLMs
                if fmt == "WebP":
                    try:
                        from PIL import Image

                        with Image.open(BytesIO(s)) as img:
                            with BytesIO() as output:
                                img.convert("RGB").save(output, format="JPEG")
                                s = output.getvalue()
                                logger.debug("Successfully converted WebP to JPEG")
                    except ImportError:
                        logger.error(
                            "Pillow (PIL) is not installed. WebP conversion skipped. "
                            "Ensure 'pillow' is in requirements.txt."
                        )
                    except Exception as e:
                        logger.warning(
                            f"Failed to convert WebP to JPEG: {e}. Sending original bytes."
                        )

                valid_snapshots.append(s)
            else:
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

        logger.debug(f"Ollama Request (Vision): model={payload['model']}, prompt='{payload['prompt']}', images_count={len(images_b64)}")

        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            res_json = response.json()
            logger.debug(f"Ollama Response (Vision): {res_json}")
            
            description = res_json.get("response", "No description generated.")
            logger.info(f"Ollama Vision Result:\n  Prompt: {prompt}\n  Response: {description}")
            return description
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
        logger.debug(f"Ollama Request (Fallback Vision): model={payload['model']}, prompt='{payload['prompt']}', images_count={len(images_b64)}")
        try:
            response = requests.post(self.url, json=payload, timeout=60)
            response.raise_for_status()
            res_json = response.json()
            logger.debug(f"Ollama Response (Fallback Vision): {res_json}")
            
            description = res_json.get("response", "No description generated.")
            logger.info(f"Ollama Fallback Vision Result:\n  Prompt: {prompt}\n  Response: {description}")
            return description
        except requests.RequestException as e:
            return f"Error: Both primary and fallback models failed. {e}"

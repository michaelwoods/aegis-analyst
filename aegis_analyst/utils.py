import logging
from io import BytesIO
from typing import List

from PIL import Image

logger = logging.getLogger(__name__)

def create_animated_gif(frames: List[bytes], duration: int = 500) -> bytes:
    """
    Create an animated GIF from a list of JPEG/PNG byte strings.
    
    :param frames: List of binary image data.
    :param duration: Duration of each frame in milliseconds.
    :return: Binary data of the animated GIF.
    """
    if not frames:
        return b""

    pil_images = []
    for f in frames:
        try:
            img = Image.open(BytesIO(f))
            # Convert to RGB to ensure consistency and resize for MQTT efficiency
            img = img.convert("RGB")
            # Limit size to ~640px width to keep MQTT payload reasonable
            if img.width > 640:
                ratio = 640 / float(img.width)
                img = img.resize((640, int(float(img.height) * ratio)), Image.Resampling.LANCZOS)
            pil_images.append(img)
        except Exception as e:
            logger.warning(f"Failed to process frame for GIF: {e}")

    if not pil_images:
        return b""

    output = BytesIO()
    # Save as animated GIF
    pil_images[0].save(
        output,
        format="GIF",
        save_all=True,
        append_images=pil_images[1:],
        duration=duration,
        loop=0 # 0 means infinite loop
    )
    
    return output.getvalue()

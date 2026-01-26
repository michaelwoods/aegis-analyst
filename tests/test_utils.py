from aegis_analyst.utils import create_animated_gif
from io import BytesIO
from PIL import Image

def test_create_animated_gif():
    # Create 2 dummy red and blue frames
    red_frame = Image.new('RGB', (100, 100), color='red')
    blue_frame = Image.new('RGB', (100, 100), color='blue')
    
    red_bytes = BytesIO()
    red_frame.save(red_bytes, format='JPEG')
    blue_bytes = BytesIO()
    blue_frame.save(blue_bytes, format='JPEG')
    
    frames = [red_bytes.getvalue(), blue_bytes.getvalue()]
    
    gif_data = create_animated_gif(frames)
    
    assert len(gif_data) > 0
    # Verify it's a GIF
    img = Image.open(BytesIO(gif_data))
    assert img.format == "GIF"
    # Verify it has multiple frames
    assert getattr(img, "is_animated", False)
    assert img.n_frames == 2

def test_create_animated_gif_empty():
    assert create_animated_gif([]) == b""

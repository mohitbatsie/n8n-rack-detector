from fastapi import FastAPI, File, UploadFile, Form
from pydantic import BaseModel
import subprocess
import base64
import io
from PIL import Image, ImageDraw, ImageFont

app = FastAPI()

class CommandPayload(BaseModel):
    cmd: str

class ImagePayload(BaseModel):
    filename: str
    file_id: str
    image_data: str

@app.post("/run")
def run_cmd(payload: CommandPayload):
    """Original endpoint for running shell commands"""
    cmd = payload.cmd
    if not cmd:
        return {"error": "No command provided"}

    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True
    )

    return {
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }

@app.post("/process-image-binary")
async def process_image_binary(
    file: UploadFile = File(...),
    filename: str = Form(...),
    file_id: str = Form(...)
):
    """New endpoint that accepts binary file upload directly"""
    try:
        # Read the uploaded file
        contents = await file.read()
        print(f"Received file: {filename}, Size: {len(contents)} bytes")
        
        # Open image
        img = Image.open(io.BytesIO(contents))
        print(f"Successfully opened image: {img.format} {img.size}")
        
        # Get image dimensions
        width, height = img.size
        
        # Create a new image with space for annotations
        new_height = height + 100
        result_img = Image.new('RGB', (width, new_height), color='white')
        
        # Paste the original image
        result_img.paste(img, (0, 0))
        
        # Add annotations
        draw = ImageDraw.Draw(result_img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        except:
            font = ImageFont.load_default()
        
        draw.text((10, height + 10), f"File: {filename}", fill='black', font=font)
        draw.text((10, height + 40), f"Dimensions: {width}x{height}", fill='black', font=font)
        draw.text((10, height + 70), "Rack Analysis Complete", fill='green', font=font)
        
        # Convert result to base64
        output = io.BytesIO()
        result_img.save(output, format='PNG')
        output.seek(0)
        
        result_base64 = base64.b64encode(output.getvalue()).decode('utf-8')
        
        print(f"Successfully processed image. Output size: {len(result_base64)} chars")
        
        return {
            "status": "success",
            "filename": f"processed_{filename}",
            "file_id": file_id,
            "image_data": result_base64,
            "width": width,
            "height": height
        }
        
    except Exception as e:
        error_msg = f"Error: {str(e)}"
        print(error_msg)
        return {
            "status": "error",
            "error": error_msg
        }

@app.post("/process-image")
def process_image(payload: ImagePayload):
    """Base64 endpoint (keeping for compatibility)"""
    try:
        print(f"Received filename: {payload.filename}")
        print(f"Received file_id: {payload.file_id}")
        print(f"Image data length: {len(payload.image_data)}")
        
        image_data_str = payload.image_data
        
        if ',' in image_data_str and image_data_str.startswith('data:'):
            image_data_str = image_data_str.split(',', 1)[1]
        
        image_data = base64.b64decode(image_data_str)
        img = Image.open(io.BytesIO(image_data))
        
        width, height = img.size
        new_height = height + 100
        result_img = Image.new('RGB', (width, new_height), color='white')
        result_img.paste(img, (0, 0))
        
        draw = ImageDraw.Draw(result_img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        except:
            font = ImageFont.load_default()
        
        draw.text((10, height + 10), f"File: {payload.filename}", fill='black', font=font)
        draw.text((10, height + 40), f"Dimensions: {width}x{height}", fill='black', font=font)
        draw.text((10, height + 70), "Rack Analysis Complete", fill='green', font=font)
        
        output = io.BytesIO()
        result_img.save(output, format='PNG')
        output.seek(0)
        
        result_base64 = base64.b64encode(output.getvalue()).decode('utf-8')
        
        return {
            "status": "success",
            "filename": f"processed_{payload.filename}",
            "file_id": payload.file_id,
            "image_data": result_base64,
            "width": width,
            "height": height
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

@app.get("/health")
def health():
    return {"status": "healthy", "message": "Worker is running"}
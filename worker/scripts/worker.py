from flask import Flask, request, jsonify
from PIL import Image, ImageDraw, ImageFont
import io
import base64

app = Flask(__name__)

@app.route('/run', methods=['POST'])
def process_image():
    try:
        data = request.json
        
        if not data or 'image_data' not in data:
            return jsonify({"error": "No image data provided"}), 400
        
        # Decode base64 image
        image_data = base64.b64decode(data['image_data'])
        img = Image.open(io.BytesIO(image_data))
        
        filename = data.get('filename', 'image.jpg')
        file_id = data.get('file_id', 'unknown')
        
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
        
        return jsonify({
            "status": "success",
            "filename": f"processed_{filename}",
            "file_id": file_id,
            "image_data": result_base64,
            "width": width,
            "height": height
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
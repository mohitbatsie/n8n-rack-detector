#!/usr/bin/env python3
"""
Retail Shelf Analyzer - Creates detailed schematics with OCR-based product detection
"""

import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pytesseract
import re

def detect_shelves(gray_img):
    """Detect horizontal shelf lines"""
    edges = cv2.Canny(gray_img, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, 
                            minLineLength=gray_img.shape[1]*0.4, 
                            maxLineGap=20)
    
    shelves = []
    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            if abs(y2 - y1) < 30:  # Horizontal lines only
                shelves.append(int((y1 + y2) / 2))
    
    # Sort shelves top to bottom and remove duplicates
    shelves = sorted(list(set(shelves)))
    return shelves

def detect_products(img, shelf_y, next_shelf_y):
    """Detect products between two shelves"""
    height = img.shape[0]
    # Crop to shelf region
    y1 = max(0, shelf_y - 10)
    y2 = min(height, next_shelf_y + 10) if next_shelf_y else height
    shelf_region = img[y1:y2, :]
    
    # Convert to grayscale
    gray = cv2.cvtColor(shelf_region, cv2.COLOR_BGR2GRAY)
    
    # Threshold to find products
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # Morphological operations to clean up
    kernel = np.ones((5,5), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    
    # Find contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    products = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if 1000 < area < 100000:  # Filter noise
            x, y, w, h = cv2.boundingRect(contour)
            # Basic aspect ratio filter
            aspect_ratio = w / float(h) if h > 0 else 0
            if 0.2 < aspect_ratio < 5:  # Reasonable product shapes
                products.append({
                    'x': x,
                    'y': y + y1,  # Adjust to full image coordinates
                    'width': w,
                    'height': h,
                    'area': area
                })
    
    # Sort left to right
    products = sorted(products, key=lambda p: p['x'])
    return products

def extract_text_from_region(img, x, y, w, h):
    """Extract text from product region using OCR"""
    # Add padding around region
    padding = 10
    y1 = max(0, y - padding)
    y2 = min(img.shape[0], y + h + padding)
    x1 = max(0, x - padding)
    x2 = min(img.shape[1], x + w + padding)
    
    region = img[y1:y2, x1:x2]
    
    # Preprocess for better OCR
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    
    # Increase contrast
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    gray = clahe.apply(gray)
    
    # Denoise
    gray = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
    
    # Threshold
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Extract text with multiple PSM modes for better results
    configs = [
        '--psm 6 --oem 3',  # Uniform block of text
        '--psm 3 --oem 3',  # Fully automatic
        '--psm 11 --oem 3', # Sparse text
    ]
    
    all_text = []
    for config in configs:
        try:
            text = pytesseract.image_to_string(binary, config=config)
            if text.strip():
                all_text.append(text.strip())
        except:
            continue
    
    # Return the longest result
    return max(all_text, key=len) if all_text else ""

def extract_price(text):
    """Extract price from OCR text"""
    # Look for price patterns
    price_patterns = [
        r'\$\s*(\d+\.?\d{0,2})',           # $12.99, $12
        r'(\d+\.\d{2})\s*(?:dollars?|USD|CAD)?',  # 12.99
        r'(\d+)\s+(?:dollars?|USD|CAD)',   # 12 dollars
        r'Price[:\s]+\$?(\d+\.?\d{0,2})',  # Price: $12.99
    ]
    
    for pattern in price_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            price_val = match.group(1)
            # Validate it's a reasonable price
            try:
                price_float = float(price_val)
                if 0.01 <= price_float <= 9999:
                    return f"${price_float:.2f}"
            except:
                continue
    
    return "N/A"

def extract_brand(text):
    """Extract brand/product name from text"""
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Filter out common noise
    noise_words = ['the', 'and', 'or', 'price', 'sale', 'new', 'off', '%']
    
    for line in lines:
        # Skip lines that are just prices or numbers
        if re.match(r'^[\d\.\$\s]+$', line):
            continue
        # Skip very short lines
        if len(line) < 3:
            continue
        # Skip lines that are mostly noise
        words = line.lower().split()
        if any(word in noise_words for word in words) and len(words) < 3:
            continue
        
        # Found a good candidate
        return line[:40]  # Limit length
    
    return "Unknown"

def create_detailed_schematic(input_path, output_path):
    """
    Create detailed retail shelf schematic with OCR-detected products, brands, and prices
    """
    print(f"Processing: {input_path}")
    
    # Read image
    img = cv2.imread(input_path)
    if img is None:
        raise ValueError(f"Could not read image: {input_path}")
    
    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    print("Detecting shelves...")
    shelves = detect_shelves(gray)
    
    if not shelves:
        # Default to 3 shelves if none detected
        shelves = [height // 4, height // 2, 3 * height // 4]
        print("No shelves detected, using default layout")
    
    print(f"Found {len(shelves)} shelves")
    
    # Create schematic with white background
    schematic = Image.new('RGB', (width, height + 200), 'white')  # Extra space for title
    draw = ImageDraw.Draw(schematic)
    
    # Load fonts
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        info_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except:
        title_font = ImageFont.load_default()
        label_font = title_font
        info_font = title_font
        small_font = title_font
    
    # Colors for different shelves
    colors = [
        (255, 220, 220),  # Light red
        (220, 255, 220),  # Light green
        (220, 220, 255),  # Light blue
        (255, 255, 220),  # Light yellow
        (255, 220, 255),  # Light magenta
        (220, 255, 255),  # Light cyan
    ]
    
    # Header
    header_height = 150
    draw.rectangle([0, 0, width, header_height], fill=(240, 240, 240), outline='black', width=3)
    draw.text((20, 20), "RETAIL SHELF SCHEMATIC", fill='black', font=title_font)
    draw.text((20, 75), f"Dimensions: {width} × {height} pixels", fill='black', font=info_font)
    draw.text((20, 105), f"Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}", 
              fill='black', font=small_font)
    
    total_products = 0
    all_products_info = []
    
    # Process each shelf
    for shelf_idx, shelf_y in enumerate(shelves):
        next_shelf_y = shelves[shelf_idx + 1] if shelf_idx + 1 < len(shelves) else height
        
        print(f"\nProcessing Shelf {shelf_idx + 1}...")
        
        # Draw shelf line (offset by header)
        shelf_y_draw = shelf_y + header_height
        draw.line([(0, shelf_y_draw), (width, shelf_y_draw)], fill='black', width=5)
        
        # Shelf label
        draw.rectangle([5, shelf_y_draw - 35, 150, shelf_y_draw - 5], 
                      fill=colors[shelf_idx % len(colors)], outline='black', width=2)
        draw.text((10, shelf_y_draw - 32), f"SHELF {shelf_idx + 1}", fill='black', font=label_font)
        
        # Detect products on this shelf
        products = detect_products(img, shelf_y, next_shelf_y)
        shelf_product_count = len(products)
        total_products += shelf_product_count
        
        print(f"  Found {shelf_product_count} products on Shelf {shelf_idx + 1}")
        print(f"  Running OCR on products...")
        
        # Draw each product
        for prod_idx, product in enumerate(products):
            x, y, w, h = product['x'], product['y'], product['width'], product['height']
            
            # Extract text using OCR
            print(f"    Product {prod_idx + 1}/{shelf_product_count}: Extracting text...")
            text = extract_text_from_region(img, x, y, w, h)
            brand = extract_brand(text)
            price = extract_price(text)
            
            print(f"      Brand: {brand}, Price: {price}")
            
            # Store info
            all_products_info.append({
                'shelf': shelf_idx + 1,
                'product': prod_idx + 1,
                'brand': brand,
                'price': price,
                'dimensions': f"{w}×{h}px"
            })
            
            # Adjust y for drawing (add header offset)
            y_draw = y + header_height
            
            # Color-coded background
            color = colors[shelf_idx % len(colors)]
            draw.rectangle([x, y_draw, x+w, y_draw+h], fill=color, outline='black', width=3)
            
            # Product number badge
            badge_size = 30
            draw.ellipse([x+5, y_draw+5, x+5+badge_size, y_draw+5+badge_size], 
                        fill='white', outline='black', width=2)
            draw.text((x+12, y_draw+8), str(prod_idx + 1), fill='black', font=info_font)
            
            # Draw product info with background
            info_y = y_draw + badge_size + 15
            max_text_width = w - 10
            
            # Brand name (truncate if needed)
            brand_display = brand if len(brand) <= 15 else brand[:12] + "..."
            draw.rectangle([x+5, info_y-2, x+w-5, info_y+20], fill='white', outline=None)
            draw.text((x + 8, info_y), brand_display, fill='black', font=info_font)
            
            # Price
            info_y += 25
            draw.rectangle([x+5, info_y-2, x+w-5, info_y+20], fill='white', outline=None)
            draw.text((x + 8, info_y), price, fill='green', font=label_font)
            
            # Dimensions
            info_y += 25
            draw.text((x + 8, info_y), f"{w}×{h}px", fill='blue', font=small_font)
    
    # Summary box at bottom
    summary_y = height + header_height + 10
    draw.rectangle([10, summary_y, width-10, summary_y + 180], 
                   fill=(250, 250, 250), outline='black', width=3)
    
    draw.text((20, summary_y + 10), "═══ SUMMARY ═══", fill='black', font=title_font)
    draw.text((20, summary_y + 60), f"Total Shelves: {len(shelves)}", fill='black', font=label_font)
    draw.text((20, summary_y + 90), f"Total Products Detected: {total_products}", fill='black', font=label_font)
    draw.text((20, summary_y + 120), f"Average Products/Shelf: {total_products/len(shelves):.1f}", 
              fill='black', font=label_font)
    
    # Save schematic
    schematic.save(output_path)
    print(f"\n✓ Schematic saved: {output_path}")
    print(f"  Total Shelves: {len(shelves)}")
    print(f"  Total Products: {total_products}")
    print("\n  Product Details:")
    for info in all_products_info:
        print(f"    Shelf {info['shelf']}, Product {info['product']}: {info['brand']} - {info['price']} ({info['dimensions']})")
    
    return True

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python rack_generator.py <input_image> <output_image>")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    
    try:
        success = create_detailed_schematic(input_path, output_path)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
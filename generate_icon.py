from PIL import Image, ImageDraw

def create_bachelor_hat(size, path):
    img = Image.new('RGBA', (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    
    # Cap colors
    cap_color = (30, 64, 175) # Blue-800 like
    tassel_color = (234, 179, 8) # Yellow-500
    
    # Draw the diamond shape (top of hat)
    # Center points
    cx, cy = size // 2, size // 2
    w = size * 0.8
    h = size * 0.4
    
    points = [
        (cx, cy - h/2), # Top
        (cx + w/2, cy), # Right
        (cx, cy + h/2), # Bottom
        (cx - w/2, cy)  # Left
    ]
    draw.polygon(points, fill=cap_color)
    
    # Draw the cap base (skull cap)
    # A curve below the diamond
    # Simplified as a rectangle/polygon for now or better arcs if possible, 
    # but polygon is easier for simple script
    base_w = w * 0.5
    base_h = h * 0.8
    base_points = [
        (cx - base_w/2, cy),
        (cx + base_w/2, cy),
        (cx + base_w/2, cy + base_h),
        (cx - base_w/2, cy + base_h)
    ]
    # Draw circle/ellipse for base?
    # Let's just draw a rectangle behind/below
    draw.rectangle(
        [(cx - base_w/2, cy), (cx + base_w/2, cy + base_h)],
        fill=cap_color
    )
    
    # Redraw diamond to cover top of base
    draw.polygon(points, fill=cap_color)
    
    # Tassel
    tassel_start = (cx, cy)
    tassel_end = (cx + w/2, cy + h)
    draw.line([tassel_start, (cx + w/2, cy)], fill=tassel_color, width=int(size*0.02))
    draw.line([(cx + w/2, cy), tassel_end], fill=tassel_color, width=int(size*0.02))
    
    # Tassel ball
    r = size * 0.05
    draw.ellipse(
        [tassel_end[0]-r, tassel_end[1]-r, tassel_end[0]+r, tassel_end[1]+r],
        fill=tassel_color
    )
    
    # Save
    img.save(path)
    print(f"Created {path}")

# Sizes for Android mipmap folders
sizes = {
    'mipmap-mdpi': 48,
    'mipmap-hdpi': 72,
    'mipmap-xhdpi': 96,
    'mipmap-xxhdpi': 144,
    'mipmap-xxxhdpi': 192,
}

base_dir = r"C:\School document\ista_pdf_site\mobile_app\android\app\src\main\res"

import os
for folder, size in sizes.items():
    path = os.path.join(base_dir, folder, "ic_launcher.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    create_bachelor_hat(size, path)

# Also save for web
web_path = r"C:\School document\ista_pdf_site\documents\static\documents\images\app-icon.png"
os.makedirs(os.path.dirname(web_path), exist_ok=True)
create_bachelor_hat(512, web_path)

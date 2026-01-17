import os
from PIL import Image

base_dir = r"C:\School document\ista_pdf_site"
icon_path = os.path.join(base_dir, "documents", "static", "documents", "images", "app-icon.png")
res_dir = os.path.join(base_dir, "mobile_app", "android", "app", "src", "main", "res")

sizes = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192
}

if not os.path.exists(icon_path):
    print(f"Error: Icon not found at {icon_path}")
    exit(1)

try:
    img = Image.open(icon_path)
    print(f"Opened icon: {icon_path} ({img.size})")

    for folder, size in sizes.items():
        folder_path = os.path.join(res_dir, folder)
        if not os.path.exists(folder_path):
            print(f"Creating directory: {folder_path}")
            os.makedirs(folder_path, exist_ok=True)
        
        # Resize and save ic_launcher.png
        resized_img = img.resize((size, size), Image.Resampling.LANCZOS)
        save_path = os.path.join(folder_path, "ic_launcher.png")
        resized_img.save(save_path, "PNG")
        print(f"Saved {save_path} ({size}x{size})")

        # Resize and save ic_launcher_round.png (same size)
        save_path_round = os.path.join(folder_path, "ic_launcher_round.png")
        # Optional: Apply circular mask if needed, but for now just saving the same image 
        # as Android usually expects a round version. 
        # If the original is square, it might look square in a round hole, but better than default.
        resized_img.save(save_path_round, "PNG")
        print(f"Saved {save_path_round} ({size}x{size})")

    print("Icons updated successfully!")

except Exception as e:
    print(f"Error updating icons: {e}")

import os
import re

def clean_tag(match):
    # match.group(0) is the whole {{ ... }} or {% ... %}
    # match.group(1) is the content inside
    content = match.group(1)
    cleaned = " ".join(content.split())
    # Identify if it was {{ or {%
    opener = match.group(0)[:2]
    closer = match.group(0)[-2:]
    return f"{opener} {cleaned} {closer}"

def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Consolidate {{ ... }}
    new_content = re.sub(r'\{\{(.*?)\}\}', clean_tag, content, flags=re.DOTALL)
    # Consolidate {% ... %}
    new_content = re.sub(r'\{%(.*?)%\}', clean_tag, new_content, flags=re.DOTALL)

    if content != new_content:
        with open(filepath, 'w', encoding='utf-8', newline='\n') as f:
            f.write(new_content)
        print(f"Fixed: {filepath}")
        return True
    else:
        print(f"No changes: {filepath}")
        return False

# Directories to check
dirs_to_check = [
    r"c:\Users\DELL\Documents\School document\ista_pdf_site\school\templates\school",
    r"c:\Users\DELL\Documents\School document\ista_pdf_site\documents\templates"
]

for template_dir in dirs_to_check:
    if os.path.exists(template_dir):
        for root, dirs, files in os.walk(template_dir):
            for file in files:
                if file.endswith('.html'):
                    fix_file(os.path.join(root, file))

import os
import re

def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Regex to find {{ ... }} blocks spanning multiple lines
    # It looks for {{ followed by anything including newlines until }}
    # [ \t\n\r]* is used to clean up whitespace around the content
    new_content = re.sub(r'\{\{[ \t\n\r]*(.*?)[ \t\n\r]*\}\}', r'{{ \1 }}', content, flags=re.DOTALL)
    
    # Also fix {% ... %} blocks
    new_content = re.sub(r'\{%[ \t\n\r]*(.*?)[ \t\n\r]*%\}', r'{% \1 %}', new_content, flags=re.DOTALL)

    if content != new_content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Fixed: {filepath}")
    else:
        print(f"No changes: {filepath}")

template_dir = r"c:\Users\DELL\Documents\School document\ista_pdf_site\school\templates\school"
for root, dirs, files in os.walk(template_dir):
    for file in files:
        if file.endswith('.html'):
            fix_file(os.path.join(root, file))

# Also check documents/templates
doc_template_dir = r"c:\Users\DELL\Documents\School document\ista_pdf_site\documents\templates"
if os.path.exists(doc_template_dir):
    for root, dirs, files in os.walk(doc_template_dir):
        for file in files:
            if file.endswith('.html'):
                fix_file(os.path.join(root, file))

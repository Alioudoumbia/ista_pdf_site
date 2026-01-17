import os

path = r"c:\Users\DELL\Documents\School document\ista_pdf_site\documents\templates\base.html"
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the space in default filter
fixed_content = content.replace('|default: 0', '|default:0')
fixed_content = fixed_content.replace('|default:  0', '|default:0')

with open(path, 'w', encoding='utf-8') as f:
    f.write(fixed_content)

print("Fixed base.html")

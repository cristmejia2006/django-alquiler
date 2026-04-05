import re

# Read views.py
with open('tienda/views.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace reverse_lazy without namespace
content = re.sub(r'reverse_lazy\("([a-z_]+)"\)', r'reverse_lazy("tienda:\1")', content)

# Write back
with open('tienda/views.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done!')
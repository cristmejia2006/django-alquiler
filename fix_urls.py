import os
import re

templates_dir = 'templates/tienda'
for filename in os.listdir(templates_dir):
    if filename.endswith('.html'):
        filepath = os.path.join(templates_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Replace url 'name' with url 'tienda:name'
        new_content = re.sub(r"url '([a-z_]+)'", r"url 'tienda:\1'", content)
        
        if content != new_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f'Fixed: {filename}')
        else:
            print(f'No changes: {filename}')

print('Done!')
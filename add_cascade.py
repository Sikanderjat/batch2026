import glob
import re

for filepath in glob.glob("app/models/*.py"):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    new_content = re.sub(r'db\.ForeignKey\((["\']\w+\.\w+["\'])\)', r'db.ForeignKey(\1, ondelete="CASCADE")', content)
    
    if new_content != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)

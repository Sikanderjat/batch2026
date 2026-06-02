import re

def replace_flash(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    def repl(m):
        indent = m.group(1)
        return indent + 'current_app.logger.error(f"Operation failed: {exc}")\n' + indent + 'flash("An error occurred while processing your request.", "danger")'
    
    new_content = re.sub(r'^([ \t]+)flash\(str\(exc\), "danger"\)', repl, content, flags=re.MULTILINE)
    
    if "current_app" not in content and "current_app" in new_content:
        new_content = new_content.replace("from flask import ", "from flask import current_app, ", 1)
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)

replace_flash(r'app\blueprints\students\routes.py')
replace_flash(r'app\blueprints\admin\routes.py')

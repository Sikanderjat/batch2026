import re
from app.models.student import Student

def slugify(text):
    if not text:
        return "student"
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    text = re.sub(r'^-+|-+$', '', text)
    return text

def generate_unique_username(name):
    base_slug = slugify(name)
    if not base_slug:
        base_slug = "student"
        
    slug = base_slug
    counter = 1
    
    while True:
        existing = Student.query.filter_by(username=slug).first()
        if not existing:
            return slug
        slug = f"{base_slug}-{counter}"
        counter += 1

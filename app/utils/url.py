def sanitize_url(url_val):
    if not url_val:
        return None
    url_val = url_val.strip()
    lower_val = url_val.lower()
    
    # Strip dangerous schemes to prevent stored XSS (javascript: / data: / vbscript:)
    if lower_val.startswith(("javascript:", "data:", "vbscript:")):
        return None
        
    # Prepend https:// if no scheme is specified to ensure safe external links
    if not (lower_val.startswith("http://") or lower_val.startswith("https://")):
        if lower_val.startswith("/"):
            return None  # reject relative paths to prevent bypasses
        return "https://" + url_val
        
    return url_val

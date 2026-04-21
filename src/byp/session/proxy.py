from urllib.parse import urlparse, unquote

def parse_proxy_url(url: str) -> dict[str, str]:
    """
    Parses a proxy URL into a dictionary compatible with Camoufox.
    
    Format: scheme://[user:pass@]host:port
    Returns: {"server": "scheme://host:port", "username": "...", "password": "..."}
    """
    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("Invalid proxy URL")
            
        # Reconstruct server part without credentials
        port_str = f":{parsed.port}" if parsed.port else ""
        server = f"{parsed.scheme}://{parsed.hostname}{port_str}"
        
        config = {"server": server}
        
        if parsed.username:
            config["username"] = unquote(parsed.username)
        if parsed.password:
            config["password"] = unquote(parsed.password)
            
        return config
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Invalid proxy URL: {str(e)}")

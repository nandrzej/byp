from urllib.parse import urlparse, unquote


def parse_proxy_url(url: str) -> dict[str, str | bool]:
    """
    Parses a proxy URL into a dictionary compatible with Camoufox.

    Format: scheme://[user:pass@]host:port
    Returns: {"server": "scheme://host:port", "username": "...", "password": "...", "remote_dns": bool}
    """
    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("Invalid proxy URL")

        scheme = parsed.scheme
        remote_dns = False

        if scheme == "socks5h":
            scheme = "socks5"
            remote_dns = True

        # Reconstruct server part without credentials
        port_str = f":{parsed.port}" if parsed.port else ""
        server = f"{scheme}://{parsed.hostname}{port_str}"

        config: dict[str, str | bool] = {"server": server}

        if remote_dns:
            config["remote_dns"] = True

        if parsed.username:
            config["username"] = unquote(parsed.username)
        if parsed.password:
            config["password"] = unquote(parsed.password)

        return config
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Invalid proxy URL: {str(e)}")

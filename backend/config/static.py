import re

# Vite bundles (name-HASH.js) and Django's collected static files (name.hash.ext)
# change filename whenever their content does.
_HASHED = (
    re.compile(r"^/assets/.+-[A-Za-z0-9_-]{8}\.(js|css)$"),
    re.compile(r"^/static/.+\.[0-9a-f]{12}\..+$"),
)


def immutable_file_test(path, url):
    """Tell WhiteNoise which files browsers may cache forever."""
    return any(pattern.match(url) for pattern in _HASHED)

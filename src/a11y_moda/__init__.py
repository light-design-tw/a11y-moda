"""a11y-moda — Taiwan MODA accessibility CLI."""
from importlib.metadata import PackageNotFoundError, version as _installed_version

try:
    # Single source of truth is pyproject.toml. Hard-coding the number here
    # silently rotted through five releases: the User-Agent below announced
    # 0.1.0 to every site we scanned while the package was already 0.5.0.
    __version__ = _installed_version("a11y-moda")
except PackageNotFoundError:  # running straight from a source tree
    __version__ = "0.0.0+unknown"

USER_AGENT = f"Mozilla/5.0 (compatible; a11y-moda/{__version__}; +https://www.light-design.com.tw)"

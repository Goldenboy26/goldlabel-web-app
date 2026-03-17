"""
Type definitions and type aliases for the application.
"""
from typing import Callable, Awaitable, Tuple, Optional

from fastapi import UploadFile

# Type alias for platform conversion functions
PlatformFunction = Callable[[UploadFile], Awaitable[Tuple[str, str, Optional[bytes]]]]


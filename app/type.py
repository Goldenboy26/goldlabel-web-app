from typing import Callable, Awaitable, Tuple, Optional

from fastapi import UploadFile

PlatformFunction = Callable[[UploadFile], Awaitable[Tuple[str, str, Optional[bytes]]]]
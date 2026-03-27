"""Browser profile manager for login state persistence."""

import os
from pathlib import Path
from typing import Optional

from config.settings import settings


class BrowserProfileManager:
    """Manages Chrome user profile for login state persistence."""

    def __init__(self):
        self.profile_dir = Path(settings.chrome_user_data_dir)
        self._ensure_profile_dir()

    def _ensure_profile_dir(self) -> None:
        """Ensure profile directory exists."""
        self.profile_dir.mkdir(parents=True, exist_ok=True)

    def get_profile_path(self) -> str:
        """Get the profile directory path."""
        return str(self.profile_dir)

    def profile_exists(self) -> bool:
        """Check if profile directory exists and has content."""
        if not self.profile_dir.exists():
            return False
        # Check for typical Chrome profile files
        cookies_file = self.profile_dir / "Default" / "Cookies"
        return cookies_file.exists()

    def clear_profile(self) -> None:
        """Clear the profile directory (for re-login)."""
        import shutil

        if self.profile_dir.exists():
            shutil.rmtree(self.profile_dir)
        self._ensure_profile_dir()

    def get_launch_args(self) -> dict[str, any]:
        """Get browser launch arguments for profile usage."""
        return {
            "user_data_dir": str(self.profile_dir),
            "headless": settings.browser_headless,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                f"--user-data-dir={self.profile_dir}",
            ],
        }

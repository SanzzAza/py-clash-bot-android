"""Android (Termux) ADB controller.

Drives the phone the bot runs on (or another device on the same Wi-Fi) without
touching the device's real screen size. The desktop bot hardcodes every click and
pixel check to a fixed 419x633 emulator frame, so instead of forcing a phone into
that tiny resolution (which would wreck its UI), this controller:

  1. downscales every captured screenshot to 419x633 before the detection layer
     sees it, so the existing reference templates keep matching, and
  2. upscales every click/swipe from 419x633 space back to the device's real
     pixel coordinates.

This keeps the rest of the bot (find.py, state_detect.py, coords.py) untouched.

To use it, point the headless entry point at this controller via the
``--emulator android`` flag (added in android/run_bot.py) or build jobs with
``EmulatorType.ANDROID``. See android/README.md for the full Termux setup.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING

import cv2
import numpy as np

from pyclashbot.bot.coords import CLAN_VOYAGE_CLOSE_BUTTON_COORDS
from pyclashbot.bot.state_detect import check_if_on_clan_voyage, check_if_on_clash_main_menu
from pyclashbot.emulators.adb_base import AdbBasedController
from pyclashbot.emulators.base import CLASH_ROYALE_PACKAGE, EmulatorNotReadyError, ReadyCheck
from pyclashbot.utils.platform import Platform

if TYPE_CHECKING:
    from pyclashbot.utils.logger import Logger

# The fixed frame the desktop bot's coordinates and templates are authored for.
REQUIRED_WIDTH = 419
REQUIRED_HEIGHT = 633


class AndroidController(AdbBasedController):
    """ADB controller for a real Android device (typically run from Termux).

    Unlike AdbController, this never calls ``wm size``/``wm density`` to reshape
    the device. It records the real screen dimensions and scales coordinates so
    the bot's 419x633 playbook lines up with the actual display.
    """

    supported_platforms = [Platform.LINUX, Platform.ANDROID]

    def __init__(
        self,
        logger: "Logger",
        device_serial: str | None = None,
        *,
        adb_path: str | None = None,
        adb_server_port: int | None = None,
    ) -> None:
        self.logger = logger
        self._auto_stop_on_del = False

        if adb_path:
            self.adb_path = adb_path
        if adb_server_port is not None:
            self.adb_server_port = adb_server_port

        self.logger.change_status("Connecting to Android device via ADB...")

        if self.device_serial is None:
            self._discover_device()

        if not self._is_connected():
            raise ConnectionError(
                f"Failed to connect to device {self.device_serial}. "
                "Ensure USB/Wi-Fi debugging is enabled and the device is authorized."
            )

        self.logger.log(f"Targeting device with serial: {self.device_serial}")

        # Real dimensions drive the coordinate transform; never overridden.
        self.device_width, self.device_height = self._read_real_size()
        if self.device_width and self.device_height:
            self.logger.log(f"Device screen: {self.device_width}x{self.device_height}")
        else:
            self.logger.log("Could not read device screen size; using 1:1 coordinates.")

    # ── size discovery (no mutation) ──

    def _read_real_size(self) -> tuple[int | None, int | None]:
        """Return the device's current (width, height) without changing it."""
        size_result = self.adb("shell wm size")
        if size_result.returncode != 0:
            return (None, None)
        output = size_result.stdout.strip()
        # Prefer the override line if present, else the physical size.
        match = re.search(r"(?:Override size|Physical size): (\d+)x(\d+)", output)
        if not match:
            return (None, None)
        return (int(match.group(1)), int(match.group(2)))

    @property
    def _scale_x(self) -> float:
        if not self.device_width:
            return 1.0
        return self.device_width / REQUIRED_WIDTH

    @property
    def _scale_y(self) -> float:
        if not self.device_height:
            return 1.0
        return self.device_height / REQUIRED_HEIGHT

    # ── lifecycle (no-ops that don't reshape the device) ──

    def create(self) -> None:
        self.logger.log("Create is not applicable for a physical Android device.")

    def configure(self) -> None:
        self.logger.log("Configure is not applicable for a physical Android device.")

    def start(self) -> None:
        self.logger.log("Start is not applicable for a physical Android device.")

    def stop(self) -> None:
        self.logger.log("Stopping bot on Android device (screen size left unchanged).")

    def abort(self) -> None:
        self.stop()

    # ── screen I/O with coordinate transform ──

    def screenshot(self) -> np.ndarray:
        """Capture the screen and downscale it to the bot's 419x633 frame."""
        result = self.adb("exec-out screencap -p", binary_output=True)
        if result.returncode != 0 or not result.stdout:
            err = result.stderr if result.stderr else b"Unknown ADB error"
            raise RuntimeError(f"ADB screencap failed: {err.decode('utf-8', 'ignore')}")

        img_array = np.frombuffer(result.stdout, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Failed to decode screenshot. Image data may be corrupt or empty.")

        # Keep the bot's hardcoded 419x633 detection layer working by presenting
        # every frame at exactly that resolution.
        if img.shape[1] != REQUIRED_WIDTH or img.shape[0] != REQUIRED_HEIGHT:
            img = cv2.resize(img, (REQUIRED_WIDTH, REQUIRED_HEIGHT), interpolation=cv2.INTER_AREA)
        return img

    def click(self, x_coord: int, y_coord: int, clicks: int = 1, interval: float = 0.0) -> None:
        dx = int(round(x_coord * self._scale_x))
        dy = int(round(y_coord * self._scale_y))
        for _ in range(max(1, clicks)):
            self.adb(f"shell input tap {dx} {dy}")
            if clicks > 1:
                time.sleep(max(0.0, interval))

    def swipe(self, x_coord1: int, y_coord1: int, x_coord2: int, y_coord2: int) -> None:
        dx1 = int(round(x_coord1 * self._scale_x))
        dy1 = int(round(y_coord1 * self._scale_y))
        dx2 = int(round(x_coord2 * self._scale_x))
        dy2 = int(round(y_coord2 * self._scale_y))
        self.adb(f"shell input swipe {dx1} {dy1} {dx2} {dy2}")

    # ── boot/launch ──

    def restart(self, *, ready: ReadyCheck | None = None) -> bool:
        """Force-stop and relaunch Clash Royale, then wait for the main menu."""
        start_ts = time.time()
        self.logger.change_status("Restarting Clash Royale on Android device...")

        is_ready = ready if ready is not None else check_if_on_clash_main_menu

        self.logger.change_status(f"Force-stopping {CLASH_ROYALE_PACKAGE}...")
        self.adb(f"shell am force-stop {CLASH_ROYALE_PACKAGE}")
        time.sleep(3)

        self.logger.change_status("Launching Clash Royale...")
        self.start_app(CLASH_ROYALE_PACKAGE)
        time.sleep(5)

        self.logger.change_status("Waiting for Clash Royale main menu...")
        deadline = time.time() + 240
        while time.time() < deadline:
            if is_ready(self):
                self.logger.change_status("Clash Royale main menu detected.")
                self.logger.log(f"App restart completed in {time.time() - start_ts:.1f}s")
                return True
            if check_if_on_clan_voyage(self):
                self.logger.change_status("Closing clan voyage page")
                self.click(*CLAN_VOYAGE_CLOSE_BUTTON_COORDS)
                time.sleep(2)
                continue
            self.click(35, 405)
            time.sleep(2)

        self.logger.change_status("Timeout waiting for Clash Royale main menu. Please check the device.")
        raise EmulatorNotReadyError("Android restart() timed out waiting for the Clash Royale main menu")


if __name__ == "__main__":
    pass

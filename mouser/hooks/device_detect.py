"""罗技设备检测 - 通过 HID 枚举识别连接的罗技鼠标"""

from loguru import logger

from mouser.utils.constants import LOGITECH_VID

KNOWN_MICE = {
    0xC52B: "Unifying Receiver (MX Master)",
    0xB023: "MX Master 3",
    0xB034: "MX Master 3S",
    0x4082: "MX Master 3S (Bluetooth)",
    0xC548: "MX Anywhere 2S",
    0xB022: "MX Anywhere 3",
    0xB025: "MX Anywhere 3 (Bluetooth)",
    0xC09D: "G502 HERO",
    0xC332: "G502 X",
    0xC33E: "G502 X PLUS",
    0xC547: "G Pro Wireless",
    0xC09F: "G Pro X Superlight",
    0xC547: "G Pro Wireless",
    0xC084: "G203",
    0xC092: "G305",
    0xC53F: "USB Receiver",
    0xC548: "Bolt Receiver",
}


def detect_logitech_mice() -> list[dict]:
    """枚举已连接的罗技鼠标设备"""
    try:
        import hid
    except ImportError:
        logger.warning("hidapi 未安装，无法检测设备")
        return []

    mice = []
    seen_pids = set()

    try:
        for device in hid.enumerate(LOGITECH_VID):
            usage_page = device.get("usage_page", 0)
            usage = device.get("usage", 0)
            pid = device.get("product_id", 0)

            # usage_page=1 (Generic Desktop), usage=2 (Mouse)
            if usage_page == 1 and usage == 2 and pid not in seen_pids:
                seen_pids.add(pid)
                mice.append({
                    "name": KNOWN_MICE.get(pid, f"Logitech ({hex(pid)})"),
                    "pid": hex(pid),
                    "vid": hex(LOGITECH_VID),
                    "serial": device.get("serial_number", ""),
                    "path": device.get("path", b"").decode("utf-8", errors="ignore"),
                    "manufacturer": device.get("manufacturer_string", "Logitech"),
                    "product": device.get("product_string", ""),
                })
    except Exception as e:
        logger.error(f"设备枚举失败: {e}")

    logger.info(f"检测到 {len(mice)} 个罗技鼠标设备")
    return mice

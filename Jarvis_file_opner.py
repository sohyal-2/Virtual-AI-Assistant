import os
import subprocess
import sys
import logging
import asyncio
from fuzzywuzzy import process
from livekit.agents import function_tool

try:
    import pygetwindow as gw
except ImportError:
    gw = None

sys.stdout.reconfigure(encoding='utf-8')


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def focus_window(title_keyword: str) -> bool:
    if not gw:
        logger.warning("⚠ pygetwindow not installed, cannot focus window")
        return False

    await asyncio.sleep(1.5)
    title_keyword = title_keyword.lower().strip()

    found = False
    for window in gw.getAllWindows():
        logger.debug(f"Window found: {window.title}")
        if title_keyword in window.title.lower():
            if window.isMinimized:
                window.restore()
            window.activate()
            logger.info(f"🪟 Window focused: {window.title}")
            found = True
            break

    if not found:
        logger.warning(f"⚠ Could not find window matching: {title_keyword}")
    return found

async def index_files(base_dirs):
    file_index = []
    for base_dir in base_dirs:
        for root, _, files in os.walk(base_dir):
            for f in files:
                file_index.append({
                    "name": f,
                    "path": os.path.join(root, f),
                    "type": "file"
                })
    logger.info(f"✅ Indexed {len(file_index)} files from: {base_dirs}")
    return file_index

async def search_file(query, index):
    choices = [item["name"] for item in index]
    if not choices:
        logger.warning("⚠ No files to match")
        return None

    best_match, score = process.extractOne(query, choices)
    logger.info(f"🔍 Matched '{query}' to '{best_match}' (Score: {score})")
    if score > 70:
        for item in index:
            if item["name"] == best_match:
                return item
    return None

async def open_file(item):
    try:
        logger.info(f"📂 Trying to open file: {item['path']}")
        if not os.path.exists(item['path']):
            logger.error("❌ File path does not exist")
            return f"❌ File does not exist: {item['path']}"

        if os.name == 'nt':
            try:
                os.startfile(item["path"])
            except Exception:
                subprocess.run(['cmd', '/c', 'start', '', item["path"]], shell=True)
        else:
            subprocess.call(['open' if sys.platform == 'darwin' else 'xdg-open', item["path"]])

        await asyncio.sleep(1)  # wait for window to appear
        focused = await focus_window(item["name"])
        if focused:
            return f"✅ File opened and focused: {item['name']}"
        else:
            return f"⚠ File opened but could not focus window: {item['name']}"
    except Exception as e:
        logger.error(f"❌ Error opening file: {e}")
        return f"❌ Failed to open file: {e}"

async def handle_command(command, index):
    item = await search_file(command, index)
    if item:
        return await open_file(item)
    else:
        logger.warning("❌ File not found")
        return "❌ File not found"

@function_tool
async def Play_file(name: str) -> str:
    folders_to_index = ["D:/"]  # You can add more folders
    index = await index_files(folders_to_index)
    command = name.strip()
    return await handle_command(command, index)

import platform
import shutil
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions

def get_browser_driver():
    system = platform.system()

    brave_paths = {
        "Darwin": "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "Linux": shutil.which("brave-browser") or shutil.which("brave"),
        "Windows": os.path.join(os.environ.get("PROGRAMFILES", "C:\\Program Files"), "BraveSoftware\\Brave-Browser\\Application\\brave.exe")
    }

    chrome_paths = {
        "Darwin": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "Linux": shutil.which("google-chrome") or shutil.which("chrome"),
        "Windows": os.path.join(os.environ.get("PROGRAMFILES", "C:\\Program Files"), "Google\\Chrome\\Application\\chrome.exe")
    }

    def create_headless_chromium_driver(binary_path):
        options = ChromeOptions()
        options.binary_location = binary_path
        options.add_argument("--headless=new")  # Modern headless mode
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        return webdriver.Chrome(service=ChromeService(), options=options)

    # 1. Try Brave
    brave_path = brave_paths.get(system)
    if brave_path and os.path.exists(brave_path):
        return create_headless_chromium_driver(brave_path)

    # 2. Try Chrome
    chrome_path = chrome_paths.get(system)
    if chrome_path and os.path.exists(chrome_path):
        return create_headless_chromium_driver(chrome_path)

    # 3. Try Safari (headless not supported)
    if system == "Darwin":
        raise RuntimeError("Safari does not support headless mode.")

    raise RuntimeError("No supported browser found (Brave, Chrome) or WebDriver is missing.")


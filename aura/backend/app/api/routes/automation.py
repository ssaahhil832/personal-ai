from fastapi import APIRouter, HTTPException, Request
from app.services.automation.windows_automation import WindowsAutomation
from app.services.automation.browser_automation import BrowserAutomation
from app.services.automation.file_operations import FileOperations

router = APIRouter(prefix="/api/automation", tags=["automation"])


@router.post("/launch")
async def launch_app(name: str):
    auto = WindowsAutomation()
    return await auto.launch_app(name)


@router.post("/close")
async def close_app(name: str):
    auto = WindowsAutomation()
    return await auto.close_app(name)


@router.post("/execute")
async def execute_command(command: str):
    auto = WindowsAutomation()
    return await auto.execute_command(command)


@router.post("/browser/navigate")
async def browser_navigate(url: str):
    browser = BrowserAutomation()
    await browser.launch()
    return await browser.navigate(url)


@router.post("/browser/search")
async def browser_search(query: str, engine: str = "google"):
    browser = BrowserAutomation()
    await browser.launch()
    return await browser.search(query, engine)


@router.post("/files/create")
async def create_file(path: str, content: str = ""):
    fo = FileOperations()
    return fo.create_file(path, content)


@router.post("/files/create-folder")
async def create_folder(path: str):
    fo = FileOperations()
    return fo.create_folder(path)


@router.post("/files/search")
async def search_files(pattern: str, root: str = str(FileOperations().get_desktop_path())):
    fo = FileOperations()
    return fo.search_files(pattern, root)


@router.get("/files/list")
async def list_directory(path: str = "."):
    fo = FileOperations()
    return fo.list_directory(path)


@router.get("/windows")
async def list_windows():
    auto = WindowsAutomation()
    return await auto.list_windows()


@router.get("/active-window")
async def active_window():
    auto = WindowsAutomation()
    return await auto.get_active_window()


@router.get("/screen")
async def screen_info():
    auto = WindowsAutomation()
    return await auto.get_screen_resolution()

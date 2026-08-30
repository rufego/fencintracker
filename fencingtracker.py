import queue
import threading

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


class FencingTracker:

    BASE_URL = "https://fencingtracker.com"

    MARTINA_PROFILE_URL = (
        "https://fencingtracker.com/"
        "p/100251009/Martina-Fernandez"
    )

    def __init__(self):
        self._commands = queue.Queue()
        self._thread = None
        self._ready = threading.Event()
        self._startup_error = None
        self._stopping = False

    # ============================================================
    # START PLAYWRIGHT WORKER
    # ============================================================

    def start(self):

        if self._thread is not None:
            return

        self._thread = threading.Thread(
            target=self._worker,
            daemon=True,
            name="FencingTracker-Playwright"
        )

        self._thread.start()

        if not self._ready.wait(timeout=30):

            raise RuntimeError(
                "Playwright worker did not start."
            )

        if self._startup_error:

            raise RuntimeError(
                f"Could not start Playwright: "
                f"{self._startup_error}"
            )

    # ============================================================
    # PLAYWRIGHT WORKER
    # ============================================================

    def _worker(self):

        playwright = None
        browser = None
        context = None
        page = None

        try:

            playwright = sync_playwright().start()

            browser = playwright.chromium.launch(
                headless=False
            )

            context = browser.new_context()

            page = context.new_page()

            self._ready.set()

            while not self._stopping:

                try:

                    command = self._commands.get(
                        timeout=0.2
                    )

                except queue.Empty:

                    continue

                try:

                    operation = command["operation"]

                    args = command.get(
                        "args",
                        {}
                    )

                    # ==================================================
                    # LOGIN
                    # ==================================================

                    if operation == "login":

                        try:
                            page.stop()
                        except Exception:
                            pass

                        page.goto(
                            self.BASE_URL,
                            wait_until="commit",
                            timeout=30000
                        )

                        page.wait_for_timeout(
                            2000
                        )

                        command["result"] = {
                            "url": page.url,
                            "title": page.title()
                        }

                    # ==================================================
                    # CURRENT URL
                    # ==================================================

                    elif operation == "get_current_url":

                        command["result"] = page.url

                    # ==================================================
                    # BROWSER STATUS
                    # ==================================================

                    elif operation == "browser_status":

                        try:

                            command["result"] = {
                                "running": True,
                                "url": page.url,
                                "title": page.title()
                            }

                        except Exception:

                            command["result"] = {
                                "running": False
                            }

                    # ==================================================
                    # GET PAGE
                    # ==================================================

                    elif operation == "get_page":

                        url = args["url"]

                        if (
                            "fencingtracker.com"
                            not in url.lower()
                        ):

                            raise ValueError(
                                "Only FencingTracker URLs "
                                "are allowed."
                            )

                        # Use the same authenticated
                        # browser context.

                        target_page = (
                            context.new_page()
                        )

                        try:

                            target_page.goto(
                                url,
                                wait_until="domcontentloaded",
                                timeout=30000
                            )

                            target_page.wait_for_timeout(
                                2500
                            )

                            command["result"] = (
                                target_page.content()
                            )

                        finally:

                            try:
                                target_page.close()
                            except Exception:
                                pass

                    # ==================================================
                    # SEARCH FENCER
                    # ==================================================

                    elif operation == "search_fencer":

                        name = args["name"]

                        if not name.strip():

                            raise ValueError(
                                "Fencer name cannot be empty."
                            )

                        # ------------------------------------------------
                        # IMPORTANT:
                        #
                        # Stop any navigation that FencingTracker may
                        # currently be performing.
                        # ------------------------------------------------

                        try:

                            page.stop()

                        except Exception:

                            pass

                        # ------------------------------------------------
                        # Navigate to homepage.
                        #
                        # wait_until="commit" is intentional.
                        #
                        # FencingTracker is a JavaScript application and
                        # may perform additional navigation after loading.
                        # ------------------------------------------------

                        try:

                            page.goto(
                                self.BASE_URL,
                                wait_until="commit",
                                timeout=30000
                            )

                        except Exception as e:

                            print(
                                "FencingTracker navigation warning:",
                                e
                            )

                        # Give the JavaScript application time
                        # to render.

                        page.wait_for_timeout(
                            2500
                        )

                        # ------------------------------------------------
                        # Locate search box
                        # ------------------------------------------------

                        search_box = None

                        selectors = [

                            'input[placeholder*="Search a fencer"]',

                            'input[placeholder*="Search a Fencer"]',

                            'input[placeholder*="fencer"]',

                            'input[placeholder*="Fencer"]',

                            'input[placeholder*="USFA"]',

                            'input[type="search"]',

                        ]

                        for selector in selectors:

                            try:

                                candidate = (
                                    page.locator(
                                        selector
                                    ).first
                                )

                                if candidate.is_visible(
                                    timeout=1000
                                ):

                                    search_box = candidate

                                    break

                            except Exception:

                                continue

                        # ------------------------------------------------
                        # Last-resort input search
                        # ------------------------------------------------

                        if search_box is None:

                            try:

                                inputs = page.locator(
                                    "input"
                                )

                                count = inputs.count()

                                for i in range(count):

                                    candidate = (
                                        inputs.nth(i)
                                    )

                                    try:

                                        if candidate.is_visible():

                                            search_box = (
                                                candidate
                                            )

                                            break

                                    except Exception:

                                        continue

                            except Exception:

                                pass

                        if search_box is None:

                            raise RuntimeError(
                                "Could not find the "
                                "FencingTracker search box."
                            )

                        # ------------------------------------------------
                        # Fill search
                        # ------------------------------------------------

                        search_box.click()

                        search_box.fill(
                            name
                        )

                        page.wait_for_timeout(
                            500
                        )

                        # ------------------------------------------------
                        # Submit search
                        # ------------------------------------------------

                        clicked = False

                        # Try a Search button first.

                        button_selectors = [

                            'button:has-text("Search")',

                            'button[type="submit"]',

                        ]

                        for selector in button_selectors:

                            try:

                                button = (
                                    page.locator(
                                        selector
                                    ).first
                                )

                                if button.is_visible():

                                    button.click()

                                    clicked = True

                                    break

                            except Exception:

                                continue

                        # ------------------------------------------------
                        # If no button was found, press Enter.
                        # ------------------------------------------------

                        if not clicked:

                            search_box.press(
                                "Enter"
                            )

                        # ------------------------------------------------
                        # Wait for results
                        # ------------------------------------------------

                        page.wait_for_timeout(
                            2500
                        )

                        try:

                            page.wait_for_load_state(
                                "networkidle",
                                timeout=5000
                            )

                        except Exception:

                            pass

                        # ------------------------------------------------
                        # Collect profile links
                        # ------------------------------------------------

                        links = []

                        anchors = page.locator(
                            'a[href*="/p/"]'
                        )

                        try:

                            count = anchors.count()

                        except Exception:

                            count = 0

                        for i in range(count):

                            try:

                                anchor = anchors.nth(i)

                                href = (
                                    anchor.get_attribute(
                                        "href"
                                    )
                                )

                                text = (
                                    anchor.inner_text()
                                    .strip()
                                )

                                if (
                                    href
                                    and "/p/" in href
                                ):

                                    if href.startswith(
                                        "/"
                                    ):

                                        href = (
                                            self.BASE_URL
                                            + href
                                        )

                                    result = {
                                        "name": text,
                                        "url": href
                                    }

                                    if result not in links:

                                        links.append(
                                            result
                                        )

                            except Exception:

                                continue

                        # ------------------------------------------------
                        # Get page text
                        # ------------------------------------------------

                        html = page.content()

                        text = (
                            self._html_to_text(
                                html
                            )
                        )

                        command["result"] = {

                            "results": links[:20],

                            "text": text[:20000],

                            "url": page.url

                        }

                    # ==================================================
                    # CLOSE
                    # ==================================================

                    elif operation == "close":

                        self._stopping = True

                        command["result"] = True

                    # ==================================================
                    # UNKNOWN OPERATION
                    # ==================================================

                    else:

                        raise ValueError(
                            f"Unknown operation: "
                            f"{operation}"
                        )

                except Exception as e:

                    command["error"] = e

                finally:

                    command["done"].set()

        except Exception as e:

            self._startup_error = e

            self._ready.set()

        finally:

            try:

                if context:
                    context.close()

            except Exception:
                pass

            try:

                if browser:
                    browser.close()

            except Exception:
                pass

            try:

                if playwright:
                    playwright.stop()

            except Exception:
                pass

    # ============================================================
    # EXECUTE COMMAND
    # ============================================================

    def _execute(
        self,
        operation,
        args=None,
        timeout=60
    ):

        self.start()

        command = {

            "operation": operation,

            "args": args or {},

            "done": threading.Event(),

            "result": None,

            "error": None

        }

        self._commands.put(
            command
        )

        if not command["done"].wait(
            timeout
        ):

            raise TimeoutError(
                f"FencingTracker operation "
                f"'{operation}' timed out."
            )

        if command["error"]:

            raise command["error"]

        return command["result"]

    # ============================================================
    # LOGIN
    # ============================================================

    def login(self):

        return self._execute(
            "login"
        )

    # ============================================================
    # BROWSER STATUS
    # ============================================================

    def browser_is_running(self):

        try:

            result = self._execute(
                "browser_status"
            )

            return result.get(
                "running",
                False
            )

        except Exception:

            return False

    # ============================================================
    # CURRENT URL
    # ============================================================

    def get_current_url(self):

        try:

            return self._execute(
                "get_current_url"
            )

        except Exception:

            return ""

    # ============================================================
    # GET PAGE HTML
    # ============================================================

    def get_page(
        self,
        url
    ):

        return self._execute(
            "get_page",
            {
                "url": url
            },
            timeout=60
        )

    # ============================================================
    # HTML TO TEXT
    # ============================================================

    @staticmethod
    def _html_to_text(
        html
    ):

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        for tag in soup(
            [
                "script",
                "style",
                "noscript",
                "svg"
            ]
        ):

            tag.decompose()

        return soup.get_text(
            "\n",
            strip=True
        )

    # ============================================================
    # PUBLIC HTML TO TEXT
    # ============================================================

    def html_to_text(
        self,
        html
    ):

        return self._html_to_text(
            html
        )

    # ============================================================
    # GET TEXT
    # ============================================================

    def get_text(
        self,
        url
    ):

        html = self.get_page(
            url
        )

        return self.html_to_text(
            html
        )

    # ============================================================
    # TEST MARTINA
    # ============================================================

    def test_martina(self):

        try:

            text = self.get_text(
                self.MARTINA_PROFILE_URL
            )

            if not text.strip():

                return (
                    "FencingTracker returned "
                    "an empty page."
                )

            return text

        except Exception as e:

            return (
                "ERROR retrieving Martina profile:\n\n"
                f"{type(e).__name__}: {e}"
            )

    # ============================================================
    # MARTINA PROFILE
    # ============================================================

    def get_martina_profile(self):

        return self.get_text(
            self.MARTINA_PROFILE_URL
        )

    # ============================================================
    # GENERIC PROFILE
    # ============================================================

    def get_profile(
        self,
        url
    ):

        if (
            "fencingtracker.com"
            not in url.lower()
        ):

            raise ValueError(
                "Only FencingTracker URLs "
                "are allowed."
            )

        return self.get_text(
            url
        )

    # ============================================================
    # SEARCH FENCER
    # ============================================================

    def search_fencer(
        self,
        name
    ):

        return self._execute(
            "search_fencer",
            {
                "name": name
            },
            timeout=60
        )

    # ============================================================
    # CLOSE
    # ============================================================

    def close(self):

        if self._thread is None:

            return

        try:

            self._execute(
                "close",
                timeout=10
            )

        except Exception:

            pass

        self._stopping = True


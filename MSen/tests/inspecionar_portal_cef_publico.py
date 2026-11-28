import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from msen.services.playwright_portal_cef import inspecionar_area_publica


CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
PORTAL = "https://www.loteriasonline.caixa.gov.br/"


def main() -> None:
    if not CHROME.exists():
        raise SystemExit("Chrome instalado não foi localizado.")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=str(CHROME),
            headless=True,
        )
        try:
            page = browser.new_page()
            resultado = inspecionar_area_publica(page, PORTAL)
            print(json.dumps(resultado, ensure_ascii=False, sort_keys=True))
        finally:
            browser.close()


if __name__ == "__main__":
    main()

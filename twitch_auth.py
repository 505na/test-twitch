import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv, set_key


ENV_PATH = Path(__file__).with_name(".env")
REDIRECT_URI = "http://localhost:17563/callback"
SCOPES = ["user:edit:broadcast"]


def _save_tokens(token_data):
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")
    if not access_token or not refresh_token:
        raise RuntimeError("Twitch nie zwrócił tokenów dostępu i odświeżania.")

    set_key(str(ENV_PATH), "TWITCH_API_TOKEN", access_token)
    set_key(str(ENV_PATH), "TWITCH_REFRESH_TOKEN", refresh_token)
    set_key(
        str(ENV_PATH),
        "TWITCH_TOKEN_EXPIRES_AT",
        str(int(time.time()) + int(token_data.get("expires_in", 0))),
    )
    os.environ["TWITCH_API_TOKEN"] = access_token
    os.environ["TWITCH_REFRESH_TOKEN"] = refresh_token


def _request_token(data):
    request = urllib.request.Request(
        "https://id.twitch.tv/oauth2/token",
        data=urllib.parse.urlencode(data).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Twitch OAuth odrzucił żądanie ({error.code}): {details}"
        ) from error
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Nie można połączyć się z Twitch OAuth: {error.reason}"
        ) from error

    return result


def refresh_access_token():
    """Refresh and persist the broadcaster's Twitch user access token."""
    load_dotenv(ENV_PATH, override=True)
    client_id = os.getenv("CLIENT_ID")
    client_secret = os.getenv("CLIENT_SECRET")
    refresh_token = os.getenv("TWITCH_REFRESH_TOKEN")
    if not client_id or not client_secret or not refresh_token:
        raise RuntimeError(
            "Brak CLIENT_ID, CLIENT_SECRET lub TWITCH_REFRESH_TOKEN w .env. "
            "Uruchom najpierw: python twitch_auth.py"
        )

    result = _request_token(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
    )
    if "user:edit:broadcast" not in result.get("scope", []):
        raise RuntimeError(
            "Token Twitch nie ma wymaganego uprawnienia user:edit:broadcast. "
            "Uruchom ponownie: python twitch_auth.py"
        )
    _save_tokens(result)
    return result["access_token"]


def authorize_broadcaster():
    """Open Twitch consent and save broadcaster tokens to the local .env."""
    load_dotenv(ENV_PATH, override=True)
    client_id = os.getenv("CLIENT_ID")
    client_secret = os.getenv("CLIENT_SECRET")
    if not client_id or not client_secret:
        raise RuntimeError("Ustaw CLIENT_ID oraz CLIENT_SECRET w pliku .env.")

    state = secrets.token_urlsafe(24)
    callback = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urlparse(self.path).query)
            callback["state"] = query.get("state", [None])[0]
            callback["code"] = query.get("code", [None])[0]
            callback["error"] = query.get("error_description", query.get("error", [None]))[0]
            self.send_response(200 if callback["code"] else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                "Autoryzacja zakończona. Możesz zamknąć tę kartę."
                .encode("utf-8")
            )

        def log_message(self, format, *args):
            return

    server = HTTPServer(("localhost", 17563), CallbackHandler)
    server.timeout = 300

    authorization_url = "https://id.twitch.tv/oauth2/authorize?" + urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "state": state,
        }
    )
    print(
        "Otwieram Twitch. Zaloguj się na konto streamera i zaakceptuj dostęp."
    )
    print(
        "Jeśli Twitch zgłosi nieprawidłowy adres przekierowania, dodaj "
        f"{REDIRECT_URI} w ustawieniach aplikacji Twitch."
    )
    webbrowser.open(authorization_url)
    try:
        server.handle_request()
    finally:
        server.server_close()

    if callback.get("state") != state:
        raise RuntimeError("Nieprawidłowy stan autoryzacji Twitch.")
    if callback.get("error"):
        raise RuntimeError(f"Autoryzacja Twitch nie powiodła się: {callback['error']}")
    if not callback.get("code"):
        raise RuntimeError("Nie otrzymano kodu autoryzacyjnego z Twitcha.")

    result = _request_token(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "code": callback["code"],
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        }
    )
    if "user:edit:broadcast" not in result.get("scope", []):
        raise RuntimeError(
            "Twitch nie przyznał uprawnienia user:edit:broadcast. "
            "Uruchom autoryzację ponownie i zaakceptuj wymagane uprawnienie."
        )
    _save_tokens(result)


if __name__ == "__main__":
    try:
        authorize_broadcaster()
    except (OSError, RuntimeError) as error:
        raise SystemExit(f"Błąd autoryzacji Twitch: {error}") from error
    print("Autoryzacja zakończona. Możesz teraz używać !mc, !fn i !cs.")

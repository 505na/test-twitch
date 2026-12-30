import json
import random
import logging
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from twitch_auth import refresh_access_token

logger = logging.getLogger("TwitchBot")
_START_TIME = time.monotonic()


def handle_test(connection, channel, username, chatters, ignored_users):
    """!test - Bot test command"""
    connection.privmsg(channel, "✅ Bot działa!")


def handle_worktime(connection, channel, username, streamer, tags):
    """!worktime - Show how long the bot process has been running"""
    is_streamer = username == streamer
    is_mod = tags.get("mod") == "1"
    is_broadcaster = "broadcaster" in tags.get("badges", "")

    if not (is_streamer or is_mod or is_broadcaster):
        connection.privmsg(
            channel,
            "Nie masz uprawnień! Tylko streamer i moderacja mogą sprawdzić czas działania bota.",
        )
        return

    elapsed_seconds = max(0, int(time.monotonic() - _START_TIME))
    days, remaining = divmod(elapsed_seconds, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes, seconds = divmod(remaining, 60)

    uptime = f"{hours:02}:{minutes:02}:{seconds:02}"
    if days:
        uptime = f"{days}d {uptime}"

    connection.privmsg(channel, f"Bot działa już: {uptime}.")


def handle_buu(connection, channel, username, chatters, ignored_users):
    """!buu - Scare a random chatter"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma kogo wystraszyć! sadCat")
        return
    connection.privmsg(channel, f"@{username} straszy @{target}! aaaa")


def handle_fmk(connection, channel, username, chatters, ignored_users):
    """!fmk - Fuck Marry Kill game"""
    valid_users = [u for u in chatters if u not in ignored_users and u != username]
    if len(valid_users) < 3:
        connection.privmsg(channel, "Potrzeba minimum 3 osób! ALERT")
        return
    users = random.sample(valid_users, 3)
    connection.privmsg(
        channel,
        f"fuck - @{users[0]} Segz, "
        f"marry - @{users[1]} peepoLove, "
        f"kill - @{users[2]} Deadge"
    )


def handle_hug(connection, channel, username, chatters, ignored_users):
    """!hug - Give a hug"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma nikogo do przytulenia! sadCat")
        return
    connection.privmsg(channel, f"@{username} serdecznie przytula @{target} hugg")


def handle_kiss(connection, channel, username, chatters, ignored_users):
    """!kiss - Give a kiss"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma komu dać buziaka! sadCat")
        return
    connection.privmsg(
        channel,
        f"@{username} daje buzaka w czółko dla @{target} catKISS"
    )


def handle_bite(connection, channel, username, chatters, ignored_users):
    """!bite - Bite a random chatter"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma kogo ugryźć! sadCat")
        return
    connection.privmsg(
        channel,
        f"@{username} gryzie @{target}! CatBite "
    )


def handle_pozew(connection, channel, username, chatters, ignored_users):
    """!pozew - Sue a random chatter"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma kogo pozwać! ALERT")
        return
    connection.privmsg(channel, f"@{username} pozywa @{target} do sądu! ⚖️")


def handle_myszka(connection, channel, username, chatters, ignored_users):
    """!myszka - Random chatter becomes mouse of the day"""
    target = get_random_chatter(chatters, ignored_users)
    if not target:
        connection.privmsg(channel, "Za mało osób żeby wybrać! ALERT ")
        return
    connection.privmsg(channel, f"Dzisiejszą myszką zostaje @{target} ohCute")


def handle_makowiec(connection, channel, username, chatters, ignored_users):
    """!makowiec - Random chatter eats a makowiec"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nikt nie je makowaca !")
        return
    connection.privmsg(channel, f"@{target} wpierdala makowca monkaO")


def handle_ship(connection, channel, username, chatters, ignored_users):
    """!ship - Ship two random chatters"""
    valid_users = [u for u in chatters if u not in ignored_users]
    if len(valid_users) < 2:
        connection.privmsg(channel, "Za mało osób na czacie! ALERT")
        return
    user1, user2 = random.sample(valid_users, 2)
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"Ship @{user1} z @{user2} ma {percent}% Sure")


def handle_60(connection, channel, username, chatters, ignored_users):
    """!60 - Random chatter becomes sixtieth of the day"""
    target = get_random_chatter(chatters, ignored_users)
    if not target:
        connection.privmsg(channel, "Za mało osób żeby wybrać! ALERT ")
        return
    connection.privmsg(channel, f"Sześćdziesioną dzisiejszego dnia zostaje @{target} monkaO")


def handle_dekiel(connection, channel, username, chatters, ignored_users):
    """!dekiel - Random chatter becomes dekiel of the day"""
    target = get_random_chatter(chatters, ignored_users)
    if not target:
        connection.privmsg(channel, "Za mało osób żeby wybrać! ALERT ")
        return
    connection.privmsg(channel, f"Deklem dzisiejszego dnia zostaje @{target} xdx")


def handle_aura(connection, channel, username, chatters, ignored_users):
    """!aura - Get today's aura"""
    aura = random.randint(-2, 1000)
    connection.privmsg(channel, f"@{username} ma dzisiaj {aura} Aury baseg")


def handle_iq(connection, channel, username, chatters, ignored_users):
    """!iq - Get today's IQ"""
    iq = random.randint(-2, 200)
    connection.privmsg(channel, f"@{username} masz {iq} iq Nerdge")


def handle_cmd(connection, channel, username, chatters, ignored_users):
    """!cmd - List viewer and moderator commands"""
    connection.privmsg(
        channel,
        "Dla widzów: !test | !buu | !fmk | !hug | !kiss | !bite | !myszka | "
        "!pozew | !makowiec | !ship | !60 | !dekiel | !aura | !iq | !gay | !cute | "
        "!adopt | !redflag | !greenflag | !jealous | !romantic | !princess | "
        "!prince | !princepałki | !princessa | !princepolo | !branie | "
        "!randka | !kawa | !cmd | !dc | !classic | !urlop"
    )
    connection.privmsg(
        channel,
        "Dla streamera i moderatorów: !worktime | !reload | !update | !mc | !fn | !cs",
    )


def handle_dc(connection, channel, username, chatters, ignored_users, discord_link):
    """!dc - Discord link"""
    connection.privmsg(channel, f"Zapraszam na Discorda! {discord_link}")


def get_random_chatter(chatters, ignored_users, exclude_user=None):
    """Get a random chatter, optionally excluding a user"""
    valid_users = [
        u for u in chatters
        if u not in ignored_users
        and u != exclude_user
    ]
    if not valid_users:
        return None
    return random.choice(valid_users)


def handle_gay(connection, channel, username, chatters, ignored_users):
    """!gay - Dzisiejszym gejem jest user"""
    target = get_random_chatter(chatters, ignored_users)
    if not target:
        connection.privmsg(channel, "Za mało osób żeby wybrać! ALERT")
        return
    connection.privmsg(channel, f"Dzisiejszym gejem zostaje @{target} Gayge")


def handle_cute(connection, channel, username, chatters, ignored_users):
    """!cute - user jest w % słodki"""
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% słodki/a SoCute ")


def handle_adopt(connection, channel, username, chatters, ignored_users):
    """!adopt - user adoptuje user"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma kogo adoptować! ALERT")
        return
    connection.privmsg(channel, f"@{username} adoptuje @{target} :d ")


def handle_redflag(connection, channel, username, chatters, ignored_users):
    """!redflag - user jest w % redflagiem"""
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% redflagiem redFLG ")


def handle_greenflag(connection, channel, username, chatters, ignored_users):
    """!greenflag - user jest w % greenflagiem"""
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% greenflagiem greenFLG ")


def handle_jealous(connection, channel, username, chatters, ignored_users):
    """!jealous - user jest w % zazdrosny o user"""
    target = get_random_chatter(chatters, ignored_users, username)
    if not target:
        connection.privmsg(channel, "Nie ma o kogo być zazdrosnym! ALERT")
        return
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% zazdrosny/a o @{target} catLook ")


def handle_romantic(connection, channel, username, chatters, ignored_users):
    """!romantic - user jest w % romantyczny"""
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% romantyczny/a  Romantic ")


def handle_Princess(connection, channel, username, chatters, ignored_users):
    """!Princess - user jest w % księżniczką"""
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% księżniczką princess ")


def handle_Prince(connection, channel, username, chatters, ignored_users):
    """!Prince - user jest w % księciem"""
    percent = random.randint(0, 100)
    connection.privmsg(channel, f"@{username} jest {percent}% księciem prince ")

def handle_branie(connection, channel, username, chatters, ignored_users):
    """!branie - randomuser ma branie na randomuser"""
    valid_users = [u for u in chatters if u not in ignored_users]
    if len(valid_users) < 2:
        connection.privmsg(channel, "Za mało osób na czacie żeby wybrać! ALERT")
        return
    user1, user2 = random.sample(valid_users, 2)
    connection.privmsg(channel, f"@{user1} ma branie na @{user2}! onniewie ")


def handle_randka(connection, channel, username, chatters, ignored_users):
    """!randka - Two random chatters go on a date"""
    ignored_users_lower = {u.lower() for u in ignored_users}
    valid_users = [u for u in chatters if u.lower() not in ignored_users_lower]
    if len(valid_users) < 2:
        connection.privmsg(channel, "Za mało osób na czacie żeby wybrać! ALERT")
        return
    user1, user2 = random.sample(valid_users, 2)
    connection.privmsg(channel, f"@{user1} idzie na randke z @{user2} BLACHARA")


def handle_kawa(connection, channel, username, chatters, ignored_users):
    """!kawa - Two random chatters go for coffee"""
    ignored_users_lower = {u.lower() for u in ignored_users}
    valid_users = [u for u in chatters if u.lower() not in ignored_users_lower]
    if len(valid_users) < 2:
        connection.privmsg(channel, "Za mało osób na czacie żeby wybrać! ALERT")
        return
    user1, user2 = random.sample(valid_users, 2)
    connection.privmsg(
        channel,
        f"@{user1} chętnie wyskoczy na kawkę z @{user2} peepoCoffee",
    )


def handle_classic(connection, channel, username, chatters, ignored_users):
    """!classic - user samo się klikło Kek """
    connection.privmsg(channel, f"@{username} samo się klikło Kek ")

def handle_urlop(connection, channel, username, chatters, ignored_users):
    """!urlop - ide na urlop """
    connection.privmsg(channel, f" ide na urlop :b  ")


def handle_princepałki(connection, channel, username, chatters, ignored_users):
    """!princepałki - Special prince response"""
    connection.privmsg(channel, f"@{username} IDZ I SE KUP! Clap")


def handle_princessa(connection, channel, username, chatters, ignored_users):
    """!princessa - Special princess response"""
    connection.privmsg(channel, f"@{username} NIE MAM, KUP SE! Clap")


def handle_princepolo(connection, channel, username, chatters, ignored_users):
    """!princepolo - Special prince response"""
    connection.privmsg(channel, f"@{username} NIE MAM, IDZ I SE KUP! Clap")


def handle_reload(connection, channel, username, streamer, tags):
    """!reload - Reload the bot (streamer and mods only)"""
    # Check if user is streamer or moderator
    is_streamer = username == streamer
    is_mod = tags.get('mod') == '1'
    is_broadcaster = tags.get('badges', '').find('broadcaster') != -1
    
    if not (is_streamer or is_mod or is_broadcaster):
        connection.privmsg(channel, f"Nie masz uprawnień! Tylko streamer i moderacja mogą przeładować bota.")
        return
    
    logger.info(f"[RELOAD] Bot przeładowywany przez {username}")
    connection.privmsg(channel, f"Przeładowuję bota... DankMods")
    
    # Restart the bot
    os.execl(sys.executable, sys.executable, sys.argv[0])


def handle_update(connection, channel, username, streamer, tags):
    """!update - Pull latest changes and restart the bot (streamer and mods only)"""
    is_streamer = username == streamer
    is_mod = tags.get('mod') == '1'
    is_broadcaster = tags.get('badges', '').find('broadcaster') != -1

    if not (is_streamer or is_mod or is_broadcaster):
        connection.privmsg(channel, "Nie masz uprawnień! Tylko streamer i moderacja mogą aktualizować bota.")
        return

    logger.info(f"[UPDATE] Aktualizacja przez {username}")
    connection.privmsg(channel, "Aktualizuję bota... DankMods")

    repo_path = os.path.dirname(os.path.abspath(__file__))
    try:
        import subprocess
        result = subprocess.run(
            ["git", "pull", "--ff-only"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            connection.privmsg(channel, f"Błąd aktualizacji: {result.stderr.strip() or result.stdout.strip() or 'brak informacji'}")
            return
        connection.privmsg(channel, "Aktualizacja zakończona. Restartuję bota...")
    except FileNotFoundError:
        connection.privmsg(channel, "Nie znaleziono git. Upewnij się, że git jest zainstalowany.")
        return

    os.execl(sys.executable, sys.executable, sys.argv[0])


def update_game_category(category, streamer):
    """Set the stream category through the Twitch Helix API."""
    client_id = os.getenv("CLIENT_ID")
    access_token = os.getenv("TWITCH_API_TOKEN")
    if not client_id:
        raise RuntimeError(
            "Ustaw CLIENT_ID w .env i uruchom: python twitch_auth.py"
        )
    if not access_token and os.getenv("TWITCH_REFRESH_TOKEN"):
        access_token = refresh_access_token()
    if not access_token:
        raise RuntimeError(
            "Brak tokenu Twitch. Uruchom jednorazowo: python twitch_auth.py"
        )

    if access_token.startswith("oauth:"):
        access_token = access_token[6:]

    headers = {
        "Client-ID": client_id,
        "Authorization": f"Bearer {access_token}",
    }

    def api_request(url, method="GET", payload=None, retry_auth=True):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        request_headers = headers.copy()
        if body is not None:
            request_headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            url,
            data=body,
            headers=request_headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                response_body = response.read()
        except urllib.error.HTTPError as error:
            if error.code == 401 and retry_auth:
                try:
                    headers["Authorization"] = (
                        f"Bearer {refresh_access_token()}"
                    )
                except RuntimeError as refresh_error:
                    raise RuntimeError(
                        f"Nie udało się odświeżyć tokenu Twitch: {refresh_error}"
                    ) from error
                return api_request(url, method, payload, retry_auth=False)

            details = error.read().decode("utf-8", errors="replace")
            try:
                details = json.loads(details).get("message", details)
            except (json.JSONDecodeError, AttributeError):
                pass
            if error.code == 401:
                details = (
                    "Sprawdź uprawnienie user:edit:broadcast oraz zgodność "
                    "CLIENT_ID z aplikacją Twitch. "
                    f"{details}"
                )
            raise RuntimeError(f"Twitch API ({error.code}): {details}") from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"Nie można połączyć się z Twitch API: {error.reason}") from error

        return json.loads(response_body) if response_body else {}

    users_url = "https://api.twitch.tv/helix/users"
    users = api_request(users_url)
    if not users.get("data"):
        raise RuntimeError(f"Nie znaleziono kanału Twitch: {streamer}.")
    authenticated_user = users["data"][0]
    if authenticated_user.get("login", "").lower() != streamer.lower():
        raise RuntimeError(
            "TWITCH_API_TOKEN należy do konta "
            f"{authenticated_user.get('login', 'nieznanego')}, a kanał to {streamer}. "
            "Uruchom python twitch_auth.py, logując się jako streamer."
        )
    broadcaster_id = authenticated_user["id"]

    games_url = "https://api.twitch.tv/helix/games?" + urllib.parse.urlencode(
        {"name": category}
    )
    games = api_request(games_url)
    if not games.get("data"):
        raise RuntimeError(f"Nie znaleziono kategorii gry: {category}.")
    game_id = games["data"][0]["id"]

    channel_url = (
        "https://api.twitch.tv/helix/channels?"
        + urllib.parse.urlencode({"broadcaster_id": broadcaster_id})
    )
    api_request(channel_url, method="PATCH", payload={"game_id": game_id})


def handle_game_category(connection, channel, username, streamer, tags, category):
    """Change the stream category (streamer and moderators only)."""
    is_streamer = username == streamer
    is_mod = tags.get("mod") == "1"
    is_broadcaster = "broadcaster" in tags.get("badges", "")
    if not (is_streamer or is_mod or is_broadcaster):
        connection.privmsg(
            channel,
            "Nie masz uprawnień! Tylko streamer i moderacja mogą zmienić kategorię.",
        )
        return

    try:
        update_game_category(category, streamer)
    except (RuntimeError, ValueError, OSError) as error:
        logger.exception("Nie udało się zmienić kategorii gry")
        connection.privmsg(channel, f"Nie udało się zmienić kategorii: {error}")
        return

    connection.privmsg(channel, f"Kategoria gry zmieniona na {category}.")


def handle_mc(connection, channel, username, streamer, tags):
    handle_game_category(connection, channel, username, streamer, tags, "Minecraft")


def handle_fn(connection, channel, username, streamer, tags):
    handle_game_category(connection, channel, username, streamer, tags, "Fortnite")


def handle_cs(connection, channel, username, streamer, tags):
    handle_game_category(connection, channel, username, streamer, tags, "Counter-Strike")


# Command registry - maps command names to handler functions
COMMANDS = {
    "!test": handle_test,
    "!worktime": handle_worktime,
    "!buu": handle_buu,
    "!fmk": handle_fmk,
    "!hug": handle_hug,
    "!kiss": handle_kiss,
    "!bite": handle_bite,
    "!pozew": handle_pozew,
    "!myszka": handle_myszka,
    "!makowiec": handle_makowiec,
    "!ship": handle_ship,
    "!60": handle_60,
    "!dekiel": handle_dekiel,
    "!aura": handle_aura,
    "!iq": handle_iq,
    "!gay": handle_gay,
    "!cute": handle_cute,
    "!adopt": handle_adopt,
    "!redflag": handle_redflag,
    "!greenflag": handle_greenflag,
    "!jealous": handle_jealous,
    "!romantic": handle_romantic,
    "!princess": handle_Princess,
    "!prince": handle_Prince,
    "!princepałki": handle_princepałki,
    "!princessa": handle_princessa,
    "!princepolo": handle_princepolo,
    "!branie": handle_branie,
    "!randka": handle_randka,
    "!kawa": handle_kawa,
    "!classic": handle_classic,
    "!urlop": handle_urlop,
    "!reload": handle_reload,
    "!update": handle_update,
    "!mc": handle_mc,
    "!fn": handle_fn,
    "!cs": handle_cs,
    "!cmd": handle_cmd,
    "!dc": handle_dc,
}


def process_command(msg, connection, channel, username, chatters, ignored_users, discord_link, streamer=None, tags=None):
    """Process a command message"""
    if tags is None:
        tags = {}

    if not msg:
        return False

    command = msg.split()[0]

    for registered_command, handler in COMMANDS.items():
        if command == registered_command:
            try:
                # Special case for !dc which needs discord_link
                if registered_command == "!dc":
                    handler(connection, channel, username, chatters, ignored_users, discord_link)
                # Special cases that need streamer and Twitch tags
                elif registered_command in {
                    "!worktime", "!reload", "!update", "!mc", "!fn", "!cs"
                }:
                    handler(connection, channel, username, streamer, tags)
                else:
                    handler(connection, channel, username, chatters, ignored_users)
            except Exception as e:
                logger.exception(f"Błąd w komendzie {registered_command}: {e}")
            return True
    return False

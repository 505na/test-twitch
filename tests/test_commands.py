import io
import json
import urllib.error

import commands
from commands import process_command


class DummyConnection:
    def __init__(self):
        self.messages = []

    def privmsg(self, channel, message):
        self.messages.append((channel, message))


def test_princespolo_does_not_match_princess():
    conn = DummyConnection()
    process_command('!princespolo', conn, '#test', 'user', [], set(), 'discord')

    assert conn.messages == []


def test_cmd_lists_viewer_and_moderator_commands_separately():
    conn = DummyConnection()

    process_command('!cmd', conn, '#test', 'viewer', [], set(), 'discord')

    assert conn.messages == [
        (
            '#test',
            'Dla widzów: !test | !buu | !fmk | !hug | !kiss | !bite | !myszka | '
            '!pozew | !makowiec | !ship | !60 | !dekiel | !aura | !iq | !gay | !cute | '
            '!adopt | !redflag | !greenflag | !jealous | !romantic | !princess | '
            '!prince | !princepałki | !princessa | !princepolo | !branie | '
            '!randka | !kawa | !cmd | !dc | !classic | !urlop',
        ),
        (
            '#test',
            'Dla streamera i moderatorów: !worktime | !reload | !update | !mc | !fn | !cs',
        ),
    ]


def test_pozew_sues_random_chatter_other_than_command_user(monkeypatch):
    conn = DummyConnection()

    def choose(users):
        assert users == ['ania']
        return 'ania'

    monkeypatch.setattr(commands.random, 'choice', choose)

    process_command(
        '!pozew',
        conn,
        '#test',
        'ola',
        {'ola', 'ania', 'nightbot'},
        {'nightbot'},
        'discord',
    )

    assert conn.messages == [('#test', '@ola pozywa @ania do sądu! ⚖️')]


def test_pozew_reports_when_there_is_no_other_chatter():
    conn = DummyConnection()

    process_command(
        '!pozew',
        conn,
        '#test',
        'ola',
        {'ola'},
        set(),
        'discord',
    )

    assert conn.messages == [('#test', 'Nie ma kogo pozwać! ALERT')]


def test_worktime_reports_elapsed_process_time(monkeypatch):
    conn = DummyConnection()
    monkeypatch.setattr(commands, '_START_TIME', 100)
    monkeypatch.setattr(commands.time, 'monotonic', lambda: 90161)

    process_command(
        '!worktime',
        conn,
        '#test',
        'moderator',
        [],
        set(),
        'discord',
        streamer='streamer',
        tags={'mod': '1'},
    )

    assert conn.messages == [('#test', 'Bot działa już: 1d 01:01:01.')]


def test_worktime_allows_streamer(monkeypatch):
    conn = DummyConnection()
    monkeypatch.setattr(commands, '_START_TIME', 100)
    monkeypatch.setattr(commands.time, 'monotonic', lambda: 160)

    process_command(
        '!worktime',
        conn,
        '#test',
        'streamer',
        [],
        set(),
        'discord',
        streamer='streamer',
        tags={},
    )

    assert conn.messages == [('#test', 'Bot działa już: 00:01:00.')]


def test_worktime_rejects_regular_viewer():
    conn = DummyConnection()

    process_command(
        '!worktime',
        conn,
        '#test',
        'viewer',
        [],
        set(),
        'discord',
        streamer='streamer',
        tags={},
    )

    assert conn.messages == [
        (
            '#test',
            'Nie masz uprawnień! Tylko streamer i moderacja mogą sprawdzić czas działania bota.',
        )
    ]


def test_randka_pairs_two_random_chatters(monkeypatch):
    conn = DummyConnection()
    monkeypatch.setattr(commands.random, 'sample', lambda users, count: ['ania', 'ola'])

    process_command('!randka', conn, '#test', 'user', {'ania', 'ola', 'nightbot'}, {'nightbot'}, 'discord')

    assert conn.messages == [('#test', '@ania idzie na randke z @ola BLACHARA')]


def test_randka_requires_two_non_ignored_chatters():
    conn = DummyConnection()

    process_command('!randka', conn, '#test', 'user', {'ania', 'nightbot'}, {'nightbot'}, 'discord')

    assert conn.messages == [('#test', 'Za mało osób na czacie żeby wybrać! ALERT')]


def test_randka_ignores_bots_case_insensitively(monkeypatch):
    conn = DummyConnection()
    monkeypatch.setattr(commands.random, 'sample', lambda users, count: sorted(users))

    process_command(
        '!randka',
        conn,
        '#test',
        'user',
        {'ania', 'ola', 'NightBot'},
        {'nightbot'},
        'discord',
    )

    assert conn.messages == [('#test', '@ania idzie na randke z @ola BLACHARA')]


def test_kawa_pairs_two_random_non_bot_chatters(monkeypatch):
    conn = DummyConnection()

    def sample(users, count):
        assert set(users) == {'ania', 'ola'}
        assert count == 2
        return ['ania', 'ola']

    monkeypatch.setattr(commands.random, 'sample', sample)

    process_command(
        '!kawa',
        conn,
        '#test',
        'user',
        {'ania', 'ola', 'NightBot'},
        {'nightbot'},
        'discord',
    )

    assert conn.messages == [
        ('#test', '@ania chętnie wyskoczy na kawkę z @ola peepoCoffee')
    ]


def test_game_category_commands_change_category_for_moderators(monkeypatch):
    conn = DummyConnection()
    updates = []
    monkeypatch.setattr(
        commands,
        'update_game_category',
        lambda category, streamer: updates.append((category, streamer)),
    )

    for command, category in (
        ('!mc', 'Minecraft'),
        ('!fn', 'Fortnite'),
        ('!cs', 'Counter-Strike'),
    ):
        process_command(
            command,
            conn,
            '#test',
            'moderator',
            [],
            set(),
            'discord',
            streamer='streamer',
            tags={'mod': '1'},
        )

    assert updates == [
        ('Minecraft', 'streamer'),
        ('Fortnite', 'streamer'),
        ('Counter-Strike', 'streamer'),
    ]
    assert conn.messages == [
        ('#test', 'Kategoria gry zmieniona na Minecraft.'),
        ('#test', 'Kategoria gry zmieniona na Fortnite.'),
        ('#test', 'Kategoria gry zmieniona na Counter-Strike.'),
    ]


def test_game_category_commands_reject_regular_viewers(monkeypatch):
    conn = DummyConnection()
    updates = []
    monkeypatch.setattr(
        commands,
        'update_game_category',
        lambda category, streamer: updates.append((category, streamer)),
    )

    process_command(
        '!fn',
        conn,
        '#test',
        'viewer',
        [],
        set(),
        'discord',
        streamer='streamer',
        tags={},
    )

    assert updates == []
    assert conn.messages == [
        (
            '#test',
            'Nie masz uprawnień! Tylko streamer i moderacja mogą zmienić kategorię.',
        )
    ]


def test_update_game_category_looks_up_ids_and_updates_channel(monkeypatch):
    monkeypatch.setenv('CLIENT_ID', 'client-id')
    monkeypatch.setenv('TWITCH_API_TOKEN', 'oauth:access-token')
    requests = []

    class DummyResponse:
        def __init__(self, data):
            self.data = data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self.data

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        if request.full_url.endswith('/users'):
            data = {'data': [{'id': '123', 'login': 'streamer'}]}
        elif request.full_url.endswith('/games?name=Fortnite'):
            data = {'data': [{'id': '456'}]}
        else:
            data = {}
        return DummyResponse(json.dumps(data).encode())

    monkeypatch.setattr(commands.urllib.request, 'urlopen', fake_urlopen)

    commands.update_game_category('Fortnite', 'streamer')

    user_request, game_request, channel_request = [
        request for request, _ in requests
    ]
    assert user_request.full_url.endswith('/helix/users')
    assert user_request.get_header('Authorization') == 'Bearer access-token'
    assert game_request.full_url.endswith('/games?name=Fortnite')
    assert channel_request.full_url.endswith('/channels?broadcaster_id=123')
    assert channel_request.get_method() == 'PATCH'
    assert channel_request.get_header('Content-type') == 'application/json'
    assert json.loads(channel_request.data) == {'game_id': '456'}
    assert all(timeout == 10 for _, timeout in requests)


def test_update_game_category_refreshes_token_after_401(monkeypatch):
    monkeypatch.setenv('CLIENT_ID', 'client-id')
    monkeypatch.setenv('TWITCH_API_TOKEN', 'expired-token')
    requests = []
    monkeypatch.setattr(
        commands,
        'refresh_access_token',
        lambda: 'refreshed-token',
    )

    class DummyResponse:
        def __init__(self, data):
            self.data = data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self.data

    def fake_urlopen(request, timeout):
        requests.append(request)
        if len(requests) == 1:
            raise urllib.error.HTTPError(
                request.full_url,
                401,
                'Unauthorized',
                {},
                io.BytesIO(b''),
            )
        if request.full_url.endswith('/users'):
            data = {'data': [{'id': '123', 'login': 'streamer'}]}
        elif request.full_url.endswith('/games?name=Fortnite'):
            data = {'data': [{'id': '456'}]}
        else:
            data = {}
        return DummyResponse(json.dumps(data).encode())

    monkeypatch.setattr(commands.urllib.request, 'urlopen', fake_urlopen)

    commands.update_game_category('Fortnite', 'streamer')

    assert requests[0].get_header('Authorization') == 'Bearer expired-token'
    assert requests[1].get_header('Authorization') == 'Bearer refreshed-token'
    assert requests[-1].get_method() == 'PATCH'
    assert json.loads(requests[-1].data) == {'game_id': '456'}

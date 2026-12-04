import pytest
from ansible import errors

from trellis.plugins.filter.filters import ssh_authorized_keys

ED25519 = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEd25519 user@host"
RSA = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQRsa user@host"
MLDSA = "ssh-mldsa44-ed25519 AAAAE3NzaC1tbGRzYTQ0LWVkMjU1MTkMldsa user@host"
URL = "https://github.com/example.keys"


def fetched(url, content):
    return [{"item": url, "content": content}]


def test_literal_keys_are_flagged_by_type() -> None:
    keys = ssh_authorized_keys([{"name": "web", "groups": ["www-data"], "keys": [ED25519, MLDSA]}])

    assert keys == [
        {"user": "web", "group": "www-data", "key": ED25519, "mldsa": False},
        {"user": "web", "group": "www-data", "key": MLDSA, "mldsa": True},
    ]


def test_url_content_is_split_into_lines() -> None:
    keys = ssh_authorized_keys(
        [{"name": "admin", "keys": [URL]}],
        fetched(URL, f"{ED25519}\n{MLDSA}\n\n{RSA}\n"),
    )

    assert [(k["key"], k["mldsa"]) for k in keys] == [(ED25519, False), (MLDSA, True), (RSA, False)]
    assert {k["user"] for k in keys} == {"admin"}


def test_extra_sources_are_added_for_their_user() -> None:
    keys = ssh_authorized_keys(
        [{"name": "web", "keys": [ED25519]}],
        extra={"web": [f"{MLDSA}\n"]},
    )

    assert [(k["user"], k["key"], k["mldsa"]) for k in keys] == [
        ("web", ED25519, False),
        ("web", MLDSA, True),
    ]


def test_empty_sources_comments_and_duplicates_are_skipped() -> None:
    keys = ssh_authorized_keys(
        [
            {"name": "web", "keys": ["", None, ED25519]},
            {"name": "admin", "keys": [ED25519]},
            {"name": "deploy"},
        ],
        extra={"web": [f"# deploy key\n{ED25519}\n"]},
    )

    assert [(k["user"], k["key"]) for k in keys] == [("web", ED25519), ("admin", ED25519)]


def test_mldsa_key_with_options_is_flagged() -> None:
    line = f'from="10.0.0.1",no-agent-forwarding {MLDSA}'

    assert ssh_authorized_keys([{"name": "web", "keys": [line]}])[0]["mldsa"] is True


def test_unfetched_url_fails() -> None:
    with pytest.raises(errors.AnsibleFilterError):
        ssh_authorized_keys([{"name": "web", "keys": [URL]}])


def test_mldsa_in_comment_is_not_flagged() -> None:
    line = f"{ED25519} ssh-mldsa backup"

    assert ssh_authorized_keys([{"name": "web", "keys": [line]}])[0]["mldsa"] is False


def test_options_with_quoted_spaces_are_flagged_by_key_type() -> None:
    options = 'command="echo ssh-mldsa44-ed25519 here",no-pty'
    keys = ssh_authorized_keys([{"name": "web", "keys": [f"{options} {ED25519}", f"{options} {MLDSA}"]}])

    assert [k["mldsa"] for k in keys] == [False, True]


def test_crlf_url_content_is_split_into_lines() -> None:
    keys = ssh_authorized_keys(
        [{"name": "admin", "keys": [URL]}],
        fetched(URL, f"{ED25519}\r\n{MLDSA}\r\n"),
    )

    assert [k["key"] for k in keys] == [ED25519, MLDSA]


def test_extra_sources_use_the_users_primary_group() -> None:
    keys = ssh_authorized_keys(
        [{"name": "web", "groups": ["www-data", "sudo"], "keys": []}],
        extra={"web": [MLDSA], "deploy": [ED25519]},
    )

    assert [(k["user"], k["group"]) for k in keys] == [("web", "www-data"), ("deploy", None)]


def test_same_key_with_a_different_comment_is_skipped() -> None:
    url_line = " ".join(MLDSA.split()[:2])
    keys = ssh_authorized_keys(
        [{"name": "web", "keys": [MLDSA, URL]}],
        fetched(URL, f"{url_line}\n"),
    )

    assert [k["key"] for k in keys] == [MLDSA]

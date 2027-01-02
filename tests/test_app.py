"""Tests for qBittorrent."""

import re

import pytest
from pytest_homeassistant_app import App
from pytest_homeassistant_app.basics import *

CONFIG = "/config/qBittorrent/config/qBittorrent.conf"
LOGIN = "/api/v2/auth/login"
VERSION = "/api/v2/app/version"


async def find_password(app: App) -> str:
    """Return the password that qBittorrent makes up, until the user chooses one."""
    await app.wait_for_log("A temporary password is provided")
    password = re.search(r"provided for this session: (\S+)", await app.logs())
    assert password
    return password[1]


@pytest.mark.parametrize(
    "option",
    [
        pytest.param(False, marks=pytest.mark.app(options={"ssl": False})),
        pytest.param(True, marks=pytest.mark.app(options={"ssl": True})),
    ],
    ids=["without_ssl", "with_ssl"],
)
async def test_port_with_another_number(app: App, option: bool) -> None:
    """The user can choose any port, and has to log in there."""
    assert app.options["ssl"] is option
    client = app.port(8080).new_session()
    address = {"Host": "homeassistant.local:18000"}
    assert (await client.get("/", headers=address)).ok

    assert (await client.get(VERSION, headers=address)).status == 403
    login = {"username": "admin", "password": "wrong"}
    await client.post(LOGIN, data=login, headers=address)
    assert (await client.get(VERSION, headers=address)).status == 403

    login["password"] = await find_password(app)
    response = await client.post(LOGIN, data=login, headers=address)
    assert response.ok, response.text
    assert (await client.get(VERSION, headers=address)).ok


@pytest.mark.app(
    files={CONFIG: "[Preferences]\nWebUI\\ServerDomains=nas.example\n"},
)
async def test_keeps_the_domains_of_the_user(app: App) -> None:
    """Someone who only allows some names, doesn't lose that because of the port."""
    client = app.port(8080)
    assert (await client.get("/", headers={"Host": "nas.example:8080"})).ok
    response = await client.get("/", headers={"Host": "other.example:8080"})
    assert response.status == 401
    assert "only works as port 8080" in await app.logs()


@pytest.mark.app(ports={"8080/tcp": 8080})
async def test_leaves_the_setting_alone_on_its_own_port(app: App) -> None:
    """Nothing has to change for those who didn't choose another number."""
    assert "HostHeaderValidation" not in await app.read_file(CONFIG)

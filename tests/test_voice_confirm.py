"""Voice confirmation answers ("yes" / "no") during countdown (#148)."""

import asyncio

from freefall.audio.utterance import confirm_answer
from freefall.config import Config
from freefall.server.session import Session


def test_confirm_answer_recognizes_yes_no_and_ignores_unrelated():
    assert confirm_answer("yes") is True
    assert confirm_answer("Yes, please!") is True
    assert confirm_answer("go ahead") is True
    assert confirm_answer("no") is False
    assert confirm_answer("Nope.") is False
    assert confirm_answer("stop") is False
    assert confirm_answer("yes open safari") is None
    assert confirm_answer("[BLANK_AUDIO]") is None


def test_session_resolves_pending_confirm_by_voice():
    async def run():
        s = Session(Config(stt="fake:yes"))
        waiter = asyncio.create_task(s.request("c1", "confirm.request", 5, confirm_id="c1", summary="send"))
        await asyncio.sleep(0)
        assert s.confirm_id == "c1"
        await s.heard("yes")
        assert await waiter is True
        assert s.confirm_id is None

        s2 = Session(Config(stt="fake:no"))
        waiter2 = asyncio.create_task(s2.request("c2", "confirm.request", 5, confirm_id="c2", summary="delete"))
        await asyncio.sleep(0)
        await s2.heard("no")
        assert await waiter2 is False

    asyncio.run(run())

"""Custom vocabulary hints for speech-to-text (#146)."""

from freefall.audio.stt import GeminiTranscription, LocalWhisper, OpenAITranscription, make_stt
from freefall.config import Config


def test_openai_and_local_whisper_include_custom_words_prompt():
    cfg = Config(stt_custom_words=["  Freefall ", "Dexter-1", "freefall", "  ", "PyObjC"])
    oai = make_stt("openai:gpt-4o-mini-transcribe", cfg)
    assert isinstance(oai, OpenAITranscription)
    assert oai.form()["prompt"] == "Freefall, Dexter-1, PyObjC"

    local = make_stt("whisper-local:", cfg)
    assert isinstance(local, LocalWhisper)
    assert local.form()["prompt"] == "Freefall, Dexter-1, PyObjC"


def test_gemini_includes_custom_words_in_prompt():
    cfg = Config(stt_language="en", stt_custom_words=["Freefall", "Jev"])
    gem = make_stt("gemini:gemini-3.5-flash-lite", cfg)
    assert isinstance(gem, GeminiTranscription)
    assert "Freefall, Jev" in gem.prompt
    assert "English" in gem.prompt


def test_empty_custom_words_omits_prompt():
    oai = make_stt("openai:gpt-4o-mini-transcribe", Config())
    assert "prompt" not in oai.form()

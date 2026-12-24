from pipeline.lines import PAGE_LEFTOVER, match_key, slice_song


def test_match_key_ignores_case_punctuation_and_ad_libs():
    assert match_key("I LOVE you, baby! (Oh yeah)") == match_key("I love you baby") == "i love you baby"


def test_match_key_keeps_a_fully_bracketed_line():
    assert match_key("(Never gonna let you go)") == "never gonna let you go"


def test_slice_keeps_the_first_spelling_once_and_in_order():
    song = "Don't go away\nI need you here\nDON'T GO AWAY!\nOh yeah, oh yeah"
    assert [text for text, _ in slice_song(song)] == ["Don't go away", "I need you here"]


def test_page_leftovers_are_noticed():
    assert PAGE_LEFTOVER.search("Over you[Chorus: Drake]")
    assert not PAGE_LEFTOVER.search("[Don't stop] second verse, same as the first")

"""Write the model's Chinese in Traditional characters, as used in Taiwan.

Only characters change, never the words that were spoken: 软件 becomes 軟件, not 軟體.
The conversion keeps the length of a text, so timed words are found by their position.
"""

import functools
import re

HAN = re.compile("[\u3400-\u9fff]")
KANA_OR_HANGUL = re.compile("[\u3040-\u30ff\uac00-\ud7a3]")


@functools.cache
def _converter():
    import opencc  # only when the first Chinese text arrives; most speech is English

    return opencc.OpenCC("s2tw").convert


def is_chinese(text: str) -> bool:
    """Tell Chinese from Japanese and Korean, which use some of the same characters.

    The model writes Chinese in Simplified characters, all in GB 2312 but for rare ones.
    Japanese adds kana, and has characters that GB 2312 lacks, such as 東 and 発.
    """
    han = "".join(HAN.findall(text))
    simplified = len(han.encode("gb2312", "ignore")) // 2
    others = len(han) - simplified + len(KANA_OR_HANGUL.findall(text))
    return simplified > 4 * others


def to_traditional(text: str) -> str:
    # Taiwanese writers mostly use 台 (台灣, 後台), where OpenCC writes 臺.
    return _converter()(text).replace("臺", "台") if is_chinese(text) else text


def convert_transcript(result) -> None:
    """Convert an mlx-audio STTOutput in place: text, segments and timed words."""
    if not is_chinese(result.text):
        return
    segments = result.segments
    # A segment is up to 35 seconds, so one in Japanese is left alone.
    before = [segment["text"] for segment in segments]
    after = [to_traditional(text) for text in before]
    separator = "" if result.text == "".join(before) else " "
    result.text = separator.join(after)
    for segment, text in zip(segments, after):
        segment["text"] = text

    # A word is converted as part of its sentence: 后 alone could be 後 or 后.
    words = [word for segment in segments for word in segment.get("words", ())]
    for word in result.unaligned_words or ():
        words.insert(word["index"], word)
    source, target, position = "".join(before), "".join(after), 0
    for word in words:
        start = source.find(word["text"], position)
        if start < 0:  # the aligner respelled it
            converted = to_traditional(word["text"])
        else:
            position = start + len(word["text"])
            converted = target[start:position]
        word.update({key: converted for key in ("word", "text") if key in word})

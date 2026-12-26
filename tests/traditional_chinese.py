"""Checks the conversion to Traditional characters. No model or gateway is needed.

services/asr/.venv/bin/python tests/traditional_chinese.py
"""

import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "services/asr"))
from traditional import convert_transcript, to_traditional  # noqa: E402


def transcript(*segments, separator="", unaligned=None):
    """Segments are texts, or lists of words that make up a text."""
    built, time = [], 0.0
    for segment in segments:
        words = []
        for word in segment if isinstance(segment, list) else []:
            words.append({"word": word, "text": word, "start": time, "end": time + 0.5})
            time += 0.5
        built.append({"text": "".join(segment), "words": words})
    return types.SimpleNamespace(
        text=separator.join(s["text"] for s in built),
        segments=built,
        unaligned_words=unaligned,
    )


def timed(result):
    return [w["word"] for s in result.segments for w in s["words"]]


class Text(unittest.TestCase):
    def test_characters_with_several_traditional_forms(self):
        for simplified, traditional in {
            "皇后走在后面,以后再说": "皇后走在後面,以後再說",
            "他发现头发太长,要去理发,发票也发给我": "他發現頭髮太長,要去理髮,發票也發給我",
            "干部说饼干很干燥,不要干涉,我们干杯": "幹部說餅乾很乾燥,不要干涉,我們乾杯",
            "房子里面离学校三公里,这里有里程碑": "房子裡面離學校三公里,這裡有里程碑",
            "我面对着墙面吃面包": "我面對著牆面吃麵包",
            "一只猫只有一只眼睛": "一隻貓只有一隻眼睛",
            "这个干扰会影响后台": "這個干擾會影響後台",
            "台风来了,台湾的电视台": "颱風來了,台灣的電視台",
        }.items():
            self.assertEqual(to_traditional(simplified), traditional)

    def test_spoken_words_are_kept(self):
        self.assertEqual(to_traditional("软件的网络视频信息"), "軟件的網絡視頻信息")

    def test_english_in_mixed_speech_is_kept(self):
        self.assertEqual(
            to_traditional("把这个 branch merge 到 main 之后,再发 PR"),
            "把這個 branch merge 到 main 之後,再發 PR",
        )

    def test_other_languages_are_kept(self):
        for text in (
            "Run the unit tests, then open a pull request.",
            "東京の大学で国際会議に参加します。",
            "図書館で勉強する学生が増えている。",
            "東京大学",
            "国際会議、発表終了",
            "오늘 회의(会议)는 세 시에 시작합니다.",
            "Ça va très bien, merci.",
            "",
        ):
            self.assertEqual(to_traditional(text), text)

    def test_traditional_text_is_kept(self):
        for text in ("這個干擾會影響後台", "皇后的頭髮很乾燥", "Open 後台 now"):
            self.assertEqual(to_traditional(text), text)

    def test_a_rare_character_does_not_make_chinese_japanese(self):
        self.assertEqual(to_traditional("王喆说这个软件很难用"), "王喆說這個軟件很難用")

    def test_one_kana_does_not_make_chinese_japanese(self):
        self.assertEqual(to_traditional("我们去吃鲜の味这家店"), "我們去吃鮮の味這家店")


class Transcript(unittest.TestCase):
    def test_words_are_converted_in_context_and_keep_their_times(self):
        result = transcript(["皇", "后", "的", "头", "发"], ["以", "后", "发", "展"])
        times = [(w["start"], w["end"]) for s in result.segments for w in s["words"]]
        convert_transcript(result)
        self.assertEqual(result.text, "皇后的頭髮以後發展")
        self.assertEqual(
            [s["text"] for s in result.segments], ["皇后的頭髮", "以後發展"]
        )
        self.assertEqual("".join(timed(result)), result.text)
        self.assertEqual(
            [(w["start"], w["end"]) for s in result.segments for w in s["words"]], times
        )

    def test_words_without_a_time(self):
        # The aligner lists them apart, with their place among all words.
        missed = [{"text": "头", "index": 2}, {"text": "发", "index": 3}]
        result = transcript(["皇", "后", "头", "发", "发", "展"], unaligned=missed)
        del result.segments[0]["words"][2:4]
        convert_transcript(result)
        self.assertEqual([w["text"] for w in missed], ["頭", "髮"])
        self.assertEqual(timed(result), ["皇", "后", "發", "展"])

    def test_separator_between_segments_is_kept(self):
        result = transcript("Run the tests.", "然后发给我", separator=" ")
        convert_transcript(result)
        self.assertEqual(result.text, "Run the tests. 然後發給我")

    def test_japanese_segment_in_a_chinese_recording(self):
        chinese = "我们开会讨论国际学会的发表内容,然后决定以后的计划和时间"
        result = transcript(chinese, "国際学会で発表します")
        convert_transcript(result)
        self.assertEqual(result.segments[1]["text"], "国際学会で発表します")
        self.assertTrue(result.segments[0]["text"].startswith("我們開會討論國際學會"))

    def test_kanji_only_segment_in_a_japanese_recording(self):
        result = transcript(
            "東京の大学で国際会議に参加しました。", "発表終了。国際学会。"
        )
        convert_transcript(result)
        self.assertEqual(result.segments[1]["text"], "発表終了。国際学会。")


if __name__ == "__main__":
    unittest.main()

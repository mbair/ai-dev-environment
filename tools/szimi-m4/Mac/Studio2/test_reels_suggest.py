import unittest

from reels_suggest import parse_srt, propose


def srt(rows):
    def time(ms):
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    return "\n\n".join(f"{i}\n{time(a)} --> {time(b)}\n{t}"
                       for i, (a, b, t) in enumerate(rows, 1))


def topic(lines, offset=0):
    return [(offset + i*5000, offset + i*5000 + 4800, t) for i, t in enumerate(lines)]


FOOD = [
    "Hogyan készül az őszi sütemény?",
    "Először megsütöm a sütőtököt,",
    "azután liszttel és fahéjjal összekeverem,",
    "végül a sütőben aranybarnára sütöm.",
]
TRIP = [
    "Az erdőben túráztunk a családdal.",
    "A hátizsákban tartalék térképet vittünk,",
    "így telefon nélkül is megtaláltuk az ösvényt,",
    "és még dél előtt elértük a kilátót.",
]
MONEY = [
    "Bevált a vásárlási listám.",
    "Egész héten összeírtam a hiányzó dolgokat,",
    "minden üzletben megnéztem a kedvezményeket,",
    "így több pénz maradt a pénztárcámban.",
]


class HungarianSRT(unittest.TestCase):
    def test_spoken_method_keeps_the_ingredients_after_comma_restart(self):
        rows = topic(["mert ezek a hozzávalók finomak,",
                      "Én úgy szoktam csinálni, hogy a körtét",
                      "felkockázom és fahéjas joghurttal összekeverem.",
                      "Egy finom, egyszerű és gyors desszert lesz belőle.",
                      "A hétvégén vendégek érkeznek hozzánk.",
                      "Ezért két adagot készítek a kedvenc finomságomból."])
        result = propose(srt(rows), 30000)
        self.assertIn("joghurttal", result[0]["excerpt"])
        self.assertTrue(result[0]["excerpt"].startswith("Én úgy"))

    def test_multiline_bom_crlf_and_hour(self):
        raw = srt([(3_600_120, 3_604_001, "Árvíztűrő\n  tükörfúrógép."),
                   (3_604_001, 3_605_500, "Következő mondat.")])
        self.assertEqual(parse_srt("\ufeff" + raw.replace("\n", "\r\n"), 3_605_500),
                         [(3_600_120, 3_604_001, "Árvíztűrő tükörfúrógép."),
                          (3_604_001, 3_605_500, "Következő mondat.")])

    def test_clamp_only_small_tail_drift(self):
        self.assertEqual(parse_srt(srt([(0, 3017, "Vége.")]), 3000), [(0, 3000, "Vége.")])
        for a, b in [(0, 3101), (3000, 3010), (3020, 3030)]:
            with self.assertRaises(ValueError):
                parse_srt(srt([(a, b, "Hibás.")]), 3000)

    def test_no_silent_skips(self):
        raw = srt(topic(FOOD))
        for malformed in ("", " ", "\ufeff", raw.replace("2\n00:", "1\n00:"),
                          raw.replace("00:00:05", "00:60:05"), raw.replace("09,800", "60,000"),
                          raw.replace("00:00:05", "00:00:04"), raw.replace(" --> ", " => "),
                          raw.replace("09,800", "05,000"), raw.replace("1\n", "a\n"),
                          raw.replace("\n\n", "\n"), raw.replace(FOOD[0], "\0"), raw.replace(FOOD[1], "")):
            with self.subTest(malformed=malformed[:45]), self.assertRaises(ValueError):
                parse_srt(malformed, 20000)


class ClipDrafts(unittest.TestCase):
    def test_three_distinct_nonoverlapping_reproducible_drafts(self):
        rows = topic(FOOD) + topic(TRIP, 24500) + topic(MONEY, 49000) + topic(FOOD, 74000)
        raw = srt(rows)
        clips = propose(raw, 94000, limit=20)
        self.assertEqual(len(clips), 3)
        self.assertEqual(len({c["id"] for c in clips}), 3)
        self.assertEqual(clips, propose(raw, 94000))
        self.assertEqual(clips[:1], propose(raw, 94000, limit=1))
        self.assertEqual([], propose(raw, 94000, limit=0))
        self.assertEqual(sum("sütemény" in c["excerpt"] for c in clips), 1)
        for c in clips:
            self.assertEqual(set(c), {"id","startMs","endMs","coverTitle","caption","reason","excerpt"})
            a, b = c["startMs"], c["endMs"]
            self.assertTrue(0 <= a < b <= 94000 and 15000 <= b-a <= 45000)
            self.assertTrue(all(not (lo < a < hi or lo < b < hi) for lo, hi, _ in rows))
            self.assertTrue(0 < len(c["coverTitle"]) <= 44)
            self.assertTrue(0 < len(c["caption"]) <= 220)
            self.assertNotIn("Ft", c["caption"])
            self.assertIn(c["caption"].strip("„”"), c["excerpt"])
        ordered = sorted(clips, key=lambda c: c["startMs"])
        self.assertTrue(all(a["endMs"] <= b["startMs"] for a, b in zip(ordered, ordered[1:])))

    def test_context_cover_and_boundaries(self):
        raw = srt(topic(FOOD, 2500))
        clip, = propose(raw, 25000)
        self.assertEqual(clip["coverTitle"], FOOD[0])
        self.assertEqual((clip["startMs"], clip["endMs"]), (2380, 22520))
        trimmed, = propose(raw, 25000, blocked=[[0, 2500], [22300, 25000]])
        self.assertEqual((trimmed["startMs"], trimmed["endMs"]), (2500, 22300))
        chapter = "Őszi sütemény a sütőből"
        contextual, = propose(raw, 25000, chapters=[[3000, chapter]])
        self.assertEqual(contextual["coverTitle"], chapter)
        unrelated, = propose(raw, 25000, chapters=[[0, "Idegen téma és kitalált ár"]])
        self.assertEqual(unrelated["coverTitle"], FOOD[0])

    def test_no_intro_outro_or_cross_chapter(self):
        raw = srt(topic(FOOD))
        self.assertEqual(propose(raw, 20000, blocked=[[9800, 10000]]), [])
        self.assertEqual(propose(raw, 20000, chapters=[[0, "Eleje"], [9900, "Másik téma"]]), [])
        with self.assertRaises(ValueError):
            propose(raw, 20000, blocked=[[4000, 2000]])
        for meta in ("Sziasztok!", "Iratkozzatok fel a csatornámra!", "A kamera most működik?"):
            self.assertEqual(propose(raw.replace(FOOD[1], meta), 20000), [])

    def test_manual_selection_needed(self):
        for rows in (topic(FOOD[:2]), topic(["És azután,"] + FOOD[1:]),
                     topic(FOOD[:-1] + ["majd folytatom…"]),
                     topic(FOOD[:-1] + ["mi legyen a maradékkal?"]),
                     topic(["Egy kis pihenő."] * 4),
                     topic(FOOD[:2]) + topic(FOOD[2:], 19000)):
            with self.subTest(rows=rows):
                self.assertEqual(propose(srt(rows), 30000), [])


if __name__ == "__main__":
    unittest.main()

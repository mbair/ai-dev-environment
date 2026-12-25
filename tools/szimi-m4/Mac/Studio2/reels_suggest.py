"""Local Hungarian clip drafts. All boundaries are on the selected movie's timeline."""
from collections import Counter
from hashlib import sha256
import re


_STAMP = r"([0-9]{2,3}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
_TIMING = re.compile(_STAMP + " --> " + _STAMP)
_MIN, _MAX = 15_000, 45_000


def parse_srt(text: str, duration_ms: int) -> list[tuple[int, int, str]]:
    """Reject the entire file on a bad cue, never bridge a silently skipped line."""
    if type(duration_ms) is not int or duration_ms <= 0:
        raise ValueError("Érvénytelen videóhossz.")
    if not isinstance(text, str) or not text.strip() or "\0" in text:
        raise ValueError("Hiányzik vagy sérült a magyar felirat.")
    raw = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    result = []
    previous = -1

    def millis(h, m, s, f):
        return ((h * 60 + m) * 60 + s) * 1000 + f

    for i, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", raw), 1):
        lines = block.split("\n")
        if (len(lines) < 3 or not re.fullmatch(r"[0-9]{1,9}", lines[0].strip())
                or int(lines[0]) <= previous or any("-->" in part for part in lines[2:])):
            raise ValueError(f"Hibás feliratblokk vagy sorszám ({i}. sor).")
        previous = int(lines[0])
        bounds = _TIMING.fullmatch(lines[1].strip())
        caption = " ".join(" ".join(lines[2:]).split())
        if not bounds or not caption:
            raise ValueError(f"Hibás időpont vagy üres szöveg a(z) {i}. feliratnál.")
        values = list(map(int, bounds.groups()))
        a, b = millis(*values[:4]), millis(*values[4:])
        # A few frames' discrepancy is possible between container and SRT.
        if a >= duration_ms or b > duration_ms + 100:
            raise ValueError("A felirat túlnyúlik a videón. Ellenőrizd a kiválasztott verziót.")
        if a >= b or (result and a < result[-1][1]):
            raise ValueError(f"Átfedő vagy fordított időpont a(z) {i}. feliratnál.")
        result.append((a, min(b, duration_ms), caption))
    return result


_END = re.compile(r'[.!?][»”"’)]*$')
_ABBREVIATION = re.compile(r'(?:\b(?:kb|pl|stb|db|vö|ill|ún|dr)|\d|\.)\.$', re.I)
_DEPENDENT = re.compile(r"^(?:és|de|vagy|illetve|mert|hogy|ugyanis|viszont|tehát|úgyhogy|"
                        r"ami|amit|amikor|azt|ezt|azért is|erről|ebből|ő|utána|még a|ez már|"
                        r"úgy van|nem tudom, mit|szóval|ja|hát ez|gondolom, hogy akkor|tényleg)\b", re.I)
_META = re.compile(r"\b(?:sziasztok|szervusztok|helló|üdvözlök|feliratkoz\w*|iratkozz\w*|"
                   r"lájkol\w*|hype-ol\w*|csatornámon|mikrofon\w*|kamera\w*|köszönöm, hogy megnéztétek)\b", re.I)
_PRACTICAL = re.compile(r"\b(?:így kész\w*|úgy szoktam|tartalék\w*|bevált(?!-e)|jártam úgy|"
                        r"kedvenc\w*|legjobban|tipp\w*|megoldás\w*|recept\w*)\b", re.I)
_VALUE = re.compile(r"\b(?:olcsóbb\w*|drágább\w*|kedvezmény\w*|akció\w*|spórol\w*|"
                    r"különbség\w*|kupon\w*|megtakarít\w*)\b", re.I)
_STOP = set(("aztán akkor most hogy nagyon kicsit ilyen olyan ezért azért volt volna viszont "
             "szerintem ugye megint majd illetve tök amit mindegy vagy tényleg egyébként pedig "
             "mert tudom úgyhogy szóval egyik tehát mikor minden amikor inkább itt még lehet "
             "csak ahogy vettem már szerint csinálni ami hanem milyen mindig nyilván nem "
             "van igen akkor éppen ugyanis teljesen ezt erről ezzel hogyha nincsenek semmilyen "
             "mivel gondolom később valószínűleg amúgy szoktam").split())


def _terms(text):
    # Short prefixes tolerate Hungarian inflections without a remote model.
    return [w[:6] for w in re.findall(r"[^\W\d_]{4,}", text.casefold()) if w not in _STOP]


def _closed(text):
    return bool(_END.search(text) and not _ABBREVIATION.search(text))


def _writing(text, chapter):
    """Select intact source phrases, never synthesize product or price claims."""
    words = Counter(_terms(text))
    if len(words) < 7 or len(text.split()) < 14:
        return None
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) >= 3 and len(set(sentences)) <= len(sentences) // 2:
        return None
    fragments = re.split(r"[,;:.!?]\s+", text)
    lists = re.findall(r"\b[^\W\d_]{5,}, [^\W\d_]{5,}, [^\W\d_]{5,}\b", text)
    headings = []
    for part in sentences + fragments + lists:
        part = re.sub(r"^(?:(?:aztán|és|hát|egyébként|ugye|úgyhogy|de|mert|tehát|hogy|illetve) )+",
                      "", part, flags=re.I).strip().rstrip(".")
        terms = _terms(part)
        if (not 9 <= len(part) <= 44 or not terms or _DEPENDENT.search(part)
                or part.split()[-1].casefold() in _STOP
                or re.match(r"(?:ha|hogyha|ami|amit|akkor|ezt|azt|ezeknek|ezeket|nem tudom|főleg)\b", part, re.I)
                or "…" in part or re.search(r"\d|[?!.\u2026]\s|\b(?:basszus|rohadt\w*)\b", part, re.I)):
            continue
        weight = (8 * part.endswith("?") + 2 * bool(_PRACTICAL.search(part)) + 6 * (part in lists) +
                  sum(min(3, words[w]) for w in set(terms)) - abs(len(part) - 27) / 12 +
                  2 * bool(re.search(r"\b(?:elfogyott|vacsoránk|reggelink|ebédünk)\b", part, re.I)))
        headings.append((weight, part[0].upper() + part[1:]))
    related = (chapter and 6 <= len(chapter) <= 44 and not re.search(r"\d", chapter)
               and any(term in words and len(term) >= 5 for term in _terms(chapter)))
    if not headings and not related:
        return None
    title = chapter if related else max(headings, key=lambda x: x[0])[1]
    # An exact quote is preferable to a fragment of a long spoken sentence.
    quotes = [s for s in sentences if 18 <= len(s) <= 214 and _closed(s)
              and len(_terms(s)) >= 2 and "…" not in s and not re.search(r"\b(?:basszus|rohadt\w*)\b", s, re.I)]
    quote = max(quotes, key=lambda s: (s.rstrip(".").casefold() != title.casefold(),
                bool(_PRACTICAL.search(s)), len(set(_terms(s)) & set(_terms(title))),
                -abs(len(s)-85)), default="")
    if not quote:
        # A long spoken sentence can carry a useful, self-contained passage.
        # Mark omissions explicitly instead of presenting it as a full quote.
        parts = re.split(r",\s+", text)
        extracts = [", ".join(parts[i:i+n]) for i in range(len(parts)) for n in (2, 3, 4)]
        valid = [s for s in extracts if 60 <= len(s) <= 175 and not re.search(
            r"[.!?…]|\b(?:basszus|rohadt\w*)\b", s, re.I)]
        segment = max(valid, key=lambda s: (bool(_PRACTICAL.search(s)), bool(re.search(r"\bnincs\b", s, re.I)),
                      len(set(_terms(title)) & set(_terms(s))), -abs(len(s)-135)), default="")
        if segment:
            quote = ("…" if not text.startswith(segment) else "") + segment + "…"
    caption = f"„{quote}”" if quote else title
    return title, caption, set(words), bool(related)


def propose(text: str, duration_ms: int, chapters=(), blocked=(), limit=3) -> list[dict]:
    """Return up to three independent, editable suggestions or an empty list."""
    rows = parse_srt(text, duration_ms)
    if type(limit) is not int or limit <= 0:
        return []
    blocked = tuple(blocked)
    for section in blocked:
        if (not isinstance(section, (tuple, list)) or len(section) != 2
                or any(type(v) is not int for v in section) or not 0 <= section[0] < section[1]):
            raise ValueError("Érvénytelen kihagyandó időszak.")
    topics = sorted((a, " ".join(title.split())) for a, title in chapters
                    if type(a) is int and 0 <= a < duration_ms and isinstance(title, str))
    pool = []
    for i, (start, _, first) in enumerate(rows):
        before = start - rows[i-1][1] if i else start
        # Spoken recipes often restart after a comma. Keep the actual method
        # with its conclusion when the new cue is an explicit how-to opening.
        method = bool(re.match(r"^(?:Én )?(?:[Úú]gy szoktam (?:csinálni|készíteni)|[Íí]gy (?:készítem|csinálom))\b",first))
        restart = method and first[0].isupper() and i and rows[i-1][2].endswith(",")
        if i and not restart and not _closed(rows[i-1][2]) and (before < 750 or not first[0].isupper()):
            continue
        if before < 2000 and _DEPENDENT.search(first):
            continue
        if re.search(r"\b(?:ez|az|ezt|azt)\s*\?", first, re.I):
            continue
        # Chapter markers are usually rounded to whole seconds.
        anchor = start + (4000 if before >= 2000 else 1100)
        chapter_time, chapter = next(((a, t) for a, t in reversed(topics) if a <= anchor), (-1, ""))
        boundary = next((a for a, _ in topics if a > anchor), duration_ms)
        # A nearby blocked section may trim padding, never the spoken words.
        left = max((stop for _, stop in blocked if stop <= start), default=0)
        right = min((lo for lo, stop in blocked if stop > start), default=duration_ms)
        a = max(left, start - min(120, before // 2))
        for j in range(i, min(i + 80, len(rows))):
            cue_start, end, last = rows[j]
            if (end - a > _MAX or end > boundary + 500 or end > right or len(last) > 1600 or _META.search(last)
                    or (j > i and cue_start - rows[j-1][1] > 2200)):
                break
            after = rows[j+1][0] - end if j+1 < len(rows) else duration_ms - end
            b = min(right, end + min(220, after // 2, _MAX - (end - a)))
            if (b - a < _MIN or not _closed(last) or last.rstrip('»”"’)').endswith("?")
                    or re.search(r"\b(?:bocsi|bocsánat)\b", last, re.I)):
                continue
            speech = " ".join(row[2] for row in rows[i:j+1])
            writing = _writing(speech, chapter)
            if not writing:
                continue
            title, caption, terms, related = writing
            question = "?" in first and len(speech.split("?")[-1].split()) >= 5
            tip, value = bool(_PRACTICAL.search(speech)), bool(_VALUE.search(speech))
            score = (2 * method + 4 * question + 4 * related + 3 * tip + 3 * value + 2 * bool(_PRACTICAL.search(title)) +
                     min(before, 600)/600 + min(after, 600)/600 -
                     abs((b-a) - 27_000)/6000 - speech.count("…") * .65 -
                     1.5 * bool(re.search(r"\b(?:rohadt\w*|bocsi)\b", speech, re.I)))
            reason = ("Kérdéssel indul, és a válasz is belefér." if question else
                      "A fejezet témáját egy lezárt részletben mutatja be." if related else
                      "Árakról vagy kedvezményekről szóló részlet." if value else
                      "Személyes tapasztalat vagy bevált ötlet." if tip else
                      "Összefüggő részlet, lezárt mondattal.")
            identity = sha256(f"{a}:{b}:{speech}".encode()).hexdigest()[:24]
            excerpt = speech if len(speech) <= 320 else speech[:319].rsplit(" ", 1)[0] + "…"
            draft = dict(id=identity, startMs=a, endMs=b, coverTitle=title, caption=caption,
                         excerpt=excerpt, reason=reason)
            pool.append((score, chapter_time, terms, draft))

    chosen, used = [], set()
    for _ in range(min(limit, 3)):
        if not pool:
            break
        item = max(pool, key=lambda x: x[0] - 3 * (x[1] in used))
        _, topic, terms, draft = item
        chosen.append(draft)
        used.add(topic)
        pool = [(s, k, w, d) for s, k, w, d in pool
                if (d["endMs"] <= draft["startMs"] or d["startMs"] >= draft["endMs"])
                and d["coverTitle"].casefold() != draft["coverTitle"].casefold()
                and len(w & terms) < .6 * min(len(w), len(terms))]
    return chosen

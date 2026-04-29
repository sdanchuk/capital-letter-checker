import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from dataclasses import dataclass
from enum import Enum
from collections import Counter, defaultdict


# Типи помилок

class ET(Enum):
    SENTENCE = "Помилка №1"
    HEADING = "Помилка №2"
    PERSON = "Помилка №3"
    GEO = "Помилка №4"
    HOLIDAY = "Помилка №5"
    RELIGION = "Помилка №6"
    ORG = "Помилка №7"
    DOC = "Помилка №8"
    AWARD = "Помилка №9"
    ABBR = "Помилка №10"


# Вбудований реєстр помилок

ERROR_REGISTRY = {
    ET.SENTENCE: {
        "name": "Початок речення / прямої мови",
        "rule": "Перше слово речення або прямої мови пишеться з великої літери."
    },
    ET.HEADING: {
        "name": "Заголовки та рубрики",
        "rule": "Перше слово заголовка або рубрики пишеться з великої літери."
    },
    ET.PERSON: {
        "name": "Власні імена людей",
        "rule": "Імена, прізвища та по батькові пишуться з великої літери."
    },
    ET.GEO: {
        "name": "Географічні назви",
        "rule": "Географічні назви пишуться з великої літери."
    },
    ET.HOLIDAY: {
        "name": "Назви свят і подій",
        "rule": "Назви свят, пам’ятних дат і важливих подій пишуться з великої літери."
    },
    ET.RELIGION: {
        "name": "Релігійні назви",
        "rule": "Релігійні назви в сакральному значенні пишуться з великої літери."
    },
    ET.ORG: {
        "name": "Назви організацій, установ і органів влади",
        "rule": "Офіційні назви установ, організацій та органів влади пишуться з великої літери."
    },
    ET.DOC: {
        "name": "Назви документів",
        "rule": "Назви документів пишуться з великої літери."
    },
    ET.AWARD: {
        "name": "Назви премій, видань, виставок",
        "rule": "Перше слово власної назви у лапках або назви премії пишеться з великої літери."
    },
    ET.ABBR: {
        "name": "Абревіатури",
        "rule": "Ініціальні абревіатури пишуться великими літерами."
    },
}


@dataclass
class Error:
    etype: ET
    word: str
    pos: int
    line: int
    desc: str
    rule: str
    fix: str


# Допоміжні функції

def cap(word: str) -> str:
    """Робить першу літеру великою, решту залишає без змін."""
    return word[0].upper() + word[1:] if word else word


def lower_first(word: str) -> str:
    """Робить першу літеру малою, решту залишає без змін."""
    return word[0].lower() + word[1:] if word else word


def is_lower(word: str) -> bool:
    return bool(word) and word[0].islower()


def is_upper(word: str) -> bool:
    return bool(word) and word[0].isupper()


def at_sentence_start(line: str, pos: int) -> bool:
    """
    Перевіряє, чи слово стоїть на початку речення.
    Враховує крапку, знак питання, знак оклику, три крапки та лапки.
    """
    before = line[:pos].rstrip()

    if not before:
        return True

    while before and before[-1] in '»"”':
        before = before[:-1].rstrip()

    if not before:
        return True

    return before[-1] in ".!?…"


def word_pattern(phrase: str) -> str:
    """
    Створює regex із межами слова для українського тексту.
    """
    return (
        r"(?<![А-Яа-яІіЇїЄєҐґA-Za-z])"
        + re.escape(phrase)
        + r"(?![А-Яа-яІіЇїЄєҐґA-Za-z])"
    )


# Основний інструмент перевірки

class Checker:
    """
    Програма використовує правило-орієнтований підхід:
    словники + регулярні вирази + вбудований реєстр помилок.
    """

    SERVICE = frozenset({
        "і", "й", "та", "або", "чи", "але", "проте", "однак", "зате",
        "бо", "адже", "тому", "що", "щоб", "якщо", "коли", "поки",
        "хоч", "хоча", "хай", "нехай", "ні", "не", "у", "в", "на",
        "з", "із", "зі", "за", "до", "від", "по", "при", "про",
        "над", "під", "між", "перед", "через", "без", "після",
        "понад", "це", "а", "як", "вже", "ще", "лише", "тут", "там",
        "де", "куди", "теж", "також", "саме", "тільки", "навіть"
    })

    PERSON_STEMS = {
        "іван", "петро", "василь", "михайл", "андрій", "сергій", "олег",
        "юрій", "богдан", "роман", "данило", "максим", "артем", "дмитр",
        "євген", "тарас", "остап", "марко", "денис", "руслан", "назар",
        "ярослав", "святослав", "марі", "олен", "ольг", "натал", "ірин",
        "тетян", "людмил", "галин", "оксан", "катерин", "вікторі", "юлі",
        "ларис", "наді", "леся", "ганн", "анн", "софі", "анастас",
        "дарин", "діан", "валері", "полін", "алін", "карін", "христин",
        "шевченк", "франк", "коцюбинськ", "костенк", "симоненк",
        "тичин", "рильськ", "довженк", "котляревськ", "грушевськ",
        "пасічник", "кравченк", "цимбалюк", "яровськ", "лисак",
        "кузьменк", "петров", "васильківськ", "загнітк", "гринчишин",
        "хвильов", "підмогильн", "тютюнник", "забужк", "жадан",
        "возницьк", "потебн"
    }

    GEO_FORMS = frozenset({
        "україна", "україні", "україни", "україну", "україною",
        "київ", "києві", "києва", "києву", "києвом",
        "львів", "львові", "львова", "львову", "львовом",
        "харків", "харкові", "харкова", "харкову", "харковом",
        "одеса", "одесі", "одесу", "одесою",
        "дніпро", "дніпрі", "дніпра", "дніпру", "дніпром",
        "тернопіль", "тернополі", "тернополя", "тернополем",
        "варшава", "варшаві", "варшаву", "варшавою",
        "париж", "парижі", "парижа", "парижем",
        "берлін", "берліні", "берліна", "берліном",
        "прага", "празі", "прагу", "прагою",
        "стокгольм", "стокгольмі", "стокгольма", "стокгольмом",
        "торонто",
        "донеччина", "донеччині", "донеччину", "донеччиною",
        "херсонщина", "херсонщині", "херсонщину", "херсонщиною",
        "слобожанщина", "слобожанщині", "слобожанщину", "слобожанщиною",
        "салтівка", "салтівці", "салтівку", "салтівкою",
        "університет"
    })

    GENERIC_GEO_WORDS = frozenset({
        "вулиця", "вулиці", "вулицю", "вулицею",
        "проспект", "проспекту", "проспектом",
        "площа", "площі", "площу", "площею",
        "бульвар", "бульвару", "бульваром",
        "провулок", "провулку", "провулком",
        "метро"
    })

    HOLIDAY_PHRASES = [
        "день незалежності україни",
        "дня незалежності україни",
        "день незалежності",
        "дня незалежності",
        "день конституції україни",
        "день соборності україни",
        "всеукраїнська учнівська олімпіада",
        "всеукраїнській учнівській олімпіаді",
    ]

    FIRST_CAP_HOLIDAYS = [
        "різдво христове",
        "різдво",
        "покрова",
        "покрови",
        "благовіщення",
        "великдень",
        "трійця",
        "водохреще",
        "святий вечір",
        "святим вечором"
    ]

    RELIGION_EXACT = [
        "бог", "бога", "богу", "богом",
        "господь", "господа", "господу",
        "ісус христос", "ісуса христа",
        "христос", "христа", "христу",
        "богородиця", "богородиці",
        "пресвята богородиця", "пресвятої богородиці",
        "святий дух", "святого духа",
        "євангеліє", "євангелія",
        "біблія", "біблії",
       
    ]

    RELIGION_EXCEPTIONS = frozenset({
        "слава богу",
        "боже мій",
        "господи",
        "їй-богу",
        "бог зна"
    })

    ORGS = [
        (
            r"\bверховн[а-яіїєґ]*\s+рад[а-яіїєґ]*\s+україни\b",
            "Верховна Рада України"
        ),
        (
            r"\bкабінет[а-яіїєґ]*\s+міністрів\s+україни\b",
            "Кабінет Міністрів України"
        ),
        (
            r"\bміністерств[а-яіїєґ]*\s+освіти\s+і\s+науки\s+україни\b",
            "Міністерство освіти і науки України"
        ),
        (
            r"\bміністерств[а-яіїєґ]*\s+культури\s+і\s+стратегічних\s+комунікацій\s+україни\b",
            "Міністерство культури і стратегічних комунікацій України"
        ),
        (
            r"\bміністерств[а-яіїєґ]*\s+культури\b",
            "Міністерство культури"
        ),
        (
            r"\bзбройн[а-яіїєґ]*\s+сил[а-яіїєґ]*\s+україни\b",
            "Збройні сили України"
        ),
        (
            r"\bнаціональн[а-яіїєґ]*\s+агентств[а-яіїєґ]*\s+із\s+забезпечення\s+якості\s+вищої\s+освіти\b",
            "Національне агентство із забезпечення якості вищої освіти"
        ),
        (
            r"\bінститут[а-яіїєґ]*\s+мовознавства\b",
            "Інститут мовознавства"
        ),
        (
            r"\bмал[а-яіїєґ]*\s+академі[а-яіїєґ]*\s+наук\s+україни\b",
            "Мала академія наук України"
        ),
        (
            r"\bнаціональн[а-яіїєґ]*\s+спілк[а-яіїєґ]*\s+художників\s+україни\b",
            "Національна спілка художників України"
        ),
        (
            r"\bльвівськ[а-яіїєґ]*\s+національн[а-яіїєґ]*\s+галере[а-яіїєґ]*\s+мистецтв\b",
            "Львівська національна галерея мистецтв"
        ),
        (
            r"\bодеськ[а-яіїєґ]*\s+художн[а-яіїєґ]*\s+музе[а-яіїєґ]*\b",
            "Одеський художній музей"
        ),
        (
            r"\bхарківськ[а-яіїєґ]*\s+художн[а-яіїєґ]*\s+музе[а-яіїєґ]*\b",
            "Харківський художній музей"
        ),
        (
            r"\bукраїнськ[а-яіїєґ]*\s+греко-католицьк[а-яіїєґ]*\s+церкв[а-яіїєґ]*\b",
            "Українська греко-католицька церква"
        ),
        (
            r"\bукраїнськ[а-яіїєґ]*\s+православн[а-яіїєґ]*\s+церкв[а-яіїєґ]*\b",
            "Українська православна церква"
        ),
        (
            r"\bвсеукраїнськ[а-яіїєґ]*\s+учнівськ[а-яіїєґ]*\s+олімпіад[а-яіїєґ]*\b",
            "Всеукраїнська учнівська олімпіада"
        ),
    ]

    DOCS = [
        (
            r"\bконституці[а-яіїєґ]*\s+україни\b",
            "Конституція України"
        ),
        (
            r"\bзакон[а-яіїєґ]*\s+україни\b",
            "Закон України"
        ),
        (
            r"\bдержавн[а-яіїєґ]*\s+стандарт[а-яіїєґ]*\s+базов[а-яіїєґ]*\s+середн[а-яіїєґ]*\s+освіти\b",
            "Державний стандарт базової середньої освіти"
        ),
    ]

    AWARDS = [
        (
            r"\bнаціональн[а-яіїєґ]*\s+премі[а-яіїєґ]*\s+україни\s+імені\s+тараса\s+шевченка\b",
            "Національна премія України імені Тараса Шевченка"
        ),
        (
            r"\bнаціональн[а-яіїєґ]*\s+премі[а-яіїєґ]*\s+україни\b",
            "Національна премія України"
        ),
    ]

    QUOTED_TITLES = [
        "дзеркало тижня",
        "тиждень",
        "дивослово",
        "українська мова",
        "українська мова і literatura в школі",
        "словник труднощів",
        "словник труднощів української мови",
        "орфографічний словник",
        "синтаксис сучасної української мови",
        "граматика сучасної української літературної мови",
        "слобожанщина крізь віки",
        "горобина ніч",
        "незламні",
        "нова хвиля",
        "залишки",
        "порятунок",
    ]

    ABBRS = {
        "єктс": "ЄКТС",
        "мон": "МОН",
        "нан": "НАН",
        "нмт": "НМТ",
        "оон": "ООН",
        "нато": "НАТО",
        "сша": "США",
        "єс": "ЄС",
        "зно": "ЗНО",
    }

    COLORS = {
        ET.SENTENCE: "#B71C1C",
        ET.HEADING: "#E65100",
        ET.PERSON: "#827717",
        ET.GEO: "#1565C0",
        ET.HOLIDAY: "#6A1B9A",
        ET.RELIGION: "#0D47A1",
        ET.ORG: "#1B5E20",
        ET.DOC: "#004D40",
        ET.AWARD: "#2E7D32",
        ET.ABBR: "#0277BD",
    }

    def __init__(self):
        self.org_patterns = [(re.compile(p, re.I | re.U), correct) for p, correct in self.ORGS]
        self.doc_patterns = [(re.compile(p, re.I | re.U), correct) for p, correct in self.DOCS]
        self.award_patterns = [(re.compile(p, re.I | re.U), correct) for p, correct in self.AWARDS]

    def check(self, text: str) -> list[Error]:
        errors = []
        seen = set()

        for ln, line in enumerate(text.split("\n"), 1):
            if not line.strip():
                continue

            checks = []
            checks.extend(self._sentence(line, ln))
            checks.extend(self._heading(line, ln))
            checks.extend(self._person(line, ln))
            checks.extend(self._geo(line, ln))
            checks.extend(self._holiday(line, ln))
            checks.extend(self._religion(line, ln))
            checks.extend(self._named(line, ln, self.org_patterns, ET.ORG))
            checks.extend(self._named(line, ln, self.doc_patterns, ET.DOC))
            checks.extend(self._named(line, ln, self.award_patterns, ET.AWARD))
            checks.extend(self._quoted(line, ln))
            checks.extend(self._abbr(line, ln))

            for err in checks:
                key = (err.line, err.pos, err.etype.value, err.word)
                if key not in seen:
                    seen.add(key)
                    errors.append(err)

        errors.sort(key=lambda e: (e.line, e.pos))
        return errors

    def _make_error(self, etype, word, pos, ln, desc, fix):
        return Error(
            etype=etype,
            word=word,
            pos=pos,
            line=ln,
            desc=desc,
            rule=ERROR_REGISTRY[etype]["rule"],
            fix=fix
        )

    def _sentence(self, line: str, ln: int) -> list[Error]:
        errors = []

        # початок рядка
        m = re.match(r"\s*([а-яіїєґ][а-яіїєґ'ʼ-]*)", line, re.U)
        if m:
            word = m.group(1)
            if word.lower() not in self.SERVICE and not line.strip().startswith("====="):
                errors.append(self._make_error(
                    ET.SENTENCE,
                    word,
                    m.start(1),
                    ln,
                    f"Слово «{word}» на початку речення написане з малої літери.",
                    cap(word)
                ))

        # після крапки, знака питання, оклику, трьох крапок
        for m in re.finditer(r"(?<=[.!?…])\s+[»”\"]?\s*([а-яіїєґ][а-яіїєґ'ʼ-]*)", line, re.U):
            word = m.group(1)
            if word.lower() not in self.SERVICE:
                errors.append(self._make_error(
                    ET.SENTENCE,
                    word,
                    m.start(1),
                    ln,
                    f"Слово «{word}» після кінцевого розділового знака написане з малої літери.",
                    cap(word)
                ))

        # початок прямої мови після лапок
        for m in re.finditer(r"[«\"]\s*([а-яіїєґ][а-яіїєґ'ʼ-]*)", line, re.U):
            word = m.group(1)
            tail = line[m.start():].lower()

            is_quoted_title = any(
                tail.startswith("«" + title) or tail.startswith('"' + title)
                for title in self.QUOTED_TITLES
            )

            if word.lower() not in self.SERVICE and not is_quoted_title:
                errors.append(self._make_error(
                    ET.SENTENCE,
                    word,
                    m.start(1),
                    ln,
                    f"Слово «{word}» на початку прямої мови написане з малої літери.",
                    cap(word)
                ))

        return errors

    def _heading(self, line: str, ln: int) -> list[Error]:
        errors = []
        stripped = line.strip()

        if not stripped:
            return errors

        m = re.match(r"^(Стаття\s+\d+\.\s+)([а-яіїєґ][а-яіїєґ'ʼ-]*)", stripped, re.U)
        if m:
            word = m.group(2)
            pos = line.find(word)
            errors.append(self._make_error(
                ET.HEADING,
                word,
                pos,
                ln,
                f"Рубрика після «{m.group(1).strip()}» починається з малої літери.",
                cap(word)
            ))

        # окремий заголовок, короткий рядок без крапки
        words = re.findall(r"[А-ЯІЇЄҐа-яіїєґ'ʼ-]+", stripped, re.U)
        ordinary_markers = {
            "мене", "звати", "навчаюся", "навчаюсь",
            "працюю", "живу", "було", "була", "був", "є"
        }

        looks_like_heading = (
            stripped[0].islower()
            and 3 <= len(words) <= 12
            and not stripped.endswith((".", ",", ";", ":"))
            and not any(w.lower() in ordinary_markers for w in words)
        )

        if looks_like_heading:
            word = words[0]
            if word.lower() not in self.SERVICE:
                errors.append(self._make_error(
                    ET.HEADING,
                    word,
                    line.find(word),
                    ln,
                    "Заголовок або рубрика починається з малої літери.",
                    cap(word)
                ))

        return errors

    def _person(self, line: str, ln: int) -> list[Error]:
        errors = []

        for m in re.finditer(r"\b([а-яіїєґ][а-яіїєґ'ʼ-]{2,})\b", line, re.U):
            word = m.group(1)
            wl = word.lower()

            if word[0].isupper() or wl in self.SERVICE:
                continue

            if at_sentence_start(line, m.start()):
                continue

            if any(wl.startswith(stem) for stem in self.PERSON_STEMS):
                errors.append(self._make_error(
                    ET.PERSON,
                    word,
                    m.start(),
                    ln,
                    f"Власне ім’я або прізвище «{word}» написане з малої літери.",
                    cap(word)
                ))

        return errors

    def _geo(self, line: str, ln: int) -> list[Error]:
        errors = []

        for m in re.finditer(r"\b([А-ЯІЇЄҐа-яіїєґ][А-ЯІЇЄҐа-яіїєґ'ʼ-]{2,})\b", line, re.U):
            word = m.group(1)
            wl = word.lower()

            if wl in self.GENERIC_GEO_WORDS and is_upper(word) and not at_sentence_start(line, m.start()):
                errors.append(self._make_error(
                    ET.GEO,
                    word,
                    m.start(),
                    ln,
                    f"Родове слово «{word}» у географічній назві написане з великої літери.",
                    lower_first(word)
                ))

            if wl in self.GEO_FORMS and is_lower(word) and not at_sentence_start(line, m.start()):
                errors.append(self._make_error(
                    ET.GEO,
                    word,
                    m.start(),
                    ln,
                    f"Географічну назву «{word}» написано з малої літери.",
                    cap(word)
                ))

        return errors

    def _holiday(self, line: str, ln: int) -> list[Error]:
        errors = []
        lower_line = line.lower()

        for phrase in sorted(self.HOLIDAY_PHRASES, key=len, reverse=True):
            for m in re.finditer(word_pattern(phrase), lower_line, re.U):
                fragment = line[m.start():m.end()]
                words = list(re.finditer(r"[А-ЯІЇЄҐа-яіїєґ'ʼ-]+", fragment, re.U))

                if not words:
                    continue

                if fragment.lower().startswith(("день незалежності", "дня незалежності")):
                    to_check = words[:2]
                else:
                    to_check = words[:1]

                for wm in to_check:
                    word = wm.group(0)
                    if is_lower(word):
                        errors.append(self._make_error(
                            ET.HOLIDAY,
                            word,
                            m.start() + wm.start(),
                            ln,
                            f"У назві «{fragment}» слово «{word}» написане з малої літери.",
                            cap(word)
                        ))

        for phrase in sorted(self.FIRST_CAP_HOLIDAYS, key=len, reverse=True):
            for m in re.finditer(word_pattern(phrase), lower_line, re.U):
                fragment = line[m.start():m.end()]
                first = re.match(r"[А-ЯІЇЄҐа-яіїєґ'ʼ-]+", fragment, re.U)

                if first:
                    word = first.group(0)
                    if is_lower(word) and not at_sentence_start(line, m.start()):
                        errors.append(self._make_error(
                            ET.HOLIDAY,
                            word,
                            m.start(),
                            ln,
                            f"Назву свята «{fragment}» написано з малої літери.",
                            cap(word)
                        ))

        return errors

    def _religion(self, line: str, ln: int) -> list[Error]:
        errors = []
        lower_line = line.lower()

        if any(exc in lower_line for exc in self.RELIGION_EXCEPTIONS):
            return errors

        for name in sorted(self.RELIGION_EXACT, key=len, reverse=True):
            for m in re.finditer(word_pattern(name), lower_line, re.U):
                original = line[m.start():m.end()]

                if original and is_lower(original) and not at_sentence_start(line, m.start()):
                    errors.append(self._make_error(
                        ET.RELIGION,
                        original,
                        m.start(),
                        ln,
                        f"Релігійну назву «{original}» написано з малої літери.",
                        cap(original)
                    ))

        return errors

    def _named(self, line: str, ln: int, patterns, etype: ET) -> list[Error]:
        errors = []

        for pattern, correct in patterns:
            for m in pattern.finditer(line):
                fragment = m.group()
                actual_words = list(re.finditer(r"[А-ЯІЇЄҐа-яіїєґ'ʼ-]+", fragment, re.U))
                correct_words = correct.split()

                for i, wm in enumerate(actual_words):
                    if i >= len(correct_words):
                        break

                    actual = wm.group(0)
                    expected = correct_words[i]

                    if expected and expected[0].islower():
                        continue

                    if is_lower(actual):
                        errors.append(self._make_error(
                            etype,
                            actual,
                            m.start() + wm.start(),
                            ln,
                            f"У фрагменті «{fragment}» слово «{actual}» написане з малої літери.",
                            cap(actual)
                        ))

        return errors

    def _quoted(self, line: str, ln: int) -> list[Error]:
        errors = []
        lower_line = line.lower()

        for title in sorted(self.QUOTED_TITLES, key=len, reverse=True):
            pattern = r"[«\"]\s*(" + re.escape(title) + r")"
            for m in re.finditer(pattern, lower_line, re.U):
                original = line[m.start(1):m.end(1)]
                first = re.match(r"[А-ЯІЇЄҐа-яіїєґ'ʼ-]+", original, re.U)

                if first:
                    word = first.group(0)
                    if is_lower(word):
                        errors.append(self._make_error(
                            ET.AWARD,
                            word,
                            m.start(1),
                            ln,
                            f"Назва у лапках «{original}» починається з малої літери.",
                            cap(word)
                        ))

        return errors

    def _abbr(self, line: str, ln: int) -> list[Error]:
        errors = []

        for m in re.finditer(r"\b([А-ЯІЇЄҐа-яіїєґ]{2,8})\b", line, re.U):
            word = m.group(1)
            correct = self.ABБRS.get(word.lower()) if False else self.ABBRS.get(word.lower())

            if correct and word != correct:
                errors.append(self._make_error(
                    ET.ABBR,
                    word,
                    m.start(),
                    ln,
                    f"Абревіатуру «{word}» написано неправильним регістром.",
                    correct
                ))

        return errors


# Інтерфейс

class App(tk.Tk):
    BG = "#F1F8F1"
    PANEL = "#D8EDD8"
    CARD = "#FFFFFF"
    ACCENT = "#2E7D32"
    AHOVER = "#1B5E20"
    ASOFT = "#E8F5E9"
    TEXT = "#1A3620"
    TDIM = "#4A7050"
    BORDER = "#A5C8A5"
    IBKG = "#FAFFF8"
    SEL = "#C8E6C9"

    FUI = ("Segoe UI", 12)
    FMONO = ("Consolas", 13)
    FSM = ("Segoe UI", 10)
    FBTN = ("Segoe UI", 11, "bold")

    PLACEHOLDER = "Введіть або вставте текст тут і натисніть «Перевірити»…"

    def __init__(self):
        super().__init__()

        self.checker = Checker()
        self.errors = []
        self.placeholder_active = True

        self.title("Перевірка великої літери")
        self.geometry("1350x820")
        self.minsize(1000, 650)
        self.configure(bg=self.BG)

        self._styles()
        self._ui()

    def _styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame", background=self.BG)
        style.configure("TLabel", background=self.BG, foreground=self.TEXT, font=self.FUI)

        style.configure(
            "Accent.TButton",
            background=self.ACCENT,
            foreground="#FFFFFF",
            font=self.FBTN,
            padding=(14, 7),
            borderwidth=0
        )
        style.map("Accent.TButton", background=[("active", self.AHOVER)])

        style.configure(
            "Ghost.TButton",
            background=self.BG,
            foreground=self.TEXT,
            font=self.FSM,
            padding=(8, 5),
            borderwidth=1
        )
        style.map("Ghost.TButton", background=[("active", self.ASOFT)])

        style.configure(
            "Treeview",
            background=self.CARD,
            fieldbackground=self.CARD,
            foreground=self.TEXT,
            font=self.FSM,
            rowheight=28
        )

        style.configure(
            "Treeview.Heading",
            background=self.PANEL,
            foreground=self.TEXT,
            font=("Segoe UI", 10, "bold")
        )

        style.map(
            "Treeview",
            background=[("selected", self.SEL)],
            foreground=[("selected", self.TEXT)]
        )

    def _ui(self):
        self._toolbar()

        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, padx=12, pady=(6, 12))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=1)

        self._editor(main)
        self._results(main)
        self._statusbar()

    def _toolbar(self):
        bar = tk.Frame(self, bg=self.PANEL, height=56)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        left = tk.Frame(bar, bg=self.PANEL)
        left.pack(side="left", padx=14, pady=8)

        tk.Label(
            left,
            text="Перевірка великої літери",
            bg=self.PANEL,
            fg=self.TEXT,
            font=("Segoe UI", 15, "bold")
        ).pack(side="left")

        right = tk.Frame(bar, bg=self.PANEL)
        right.pack(side="right", padx=14, pady=8)

        ttk.Button(right, text="Відкрити", style="Ghost.TButton", command=self._open).pack(side="left", padx=3)
        ttk.Button(right, text="Звіт", style="Ghost.TButton", command=self._save_report).pack(side="left", padx=3)
        ttk.Button(right, text="Довідка", style="Ghost.TButton", command=self._help).pack(side="left", padx=3)

        tk.Frame(self, bg=self.BORDER, height=1).pack(fill="x")

    def _editor(self, parent):
        frame = ttk.Frame(parent)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        head = tk.Frame(frame, bg=self.BG)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        tk.Label(
            head,
            text="Текст для перевірки",
            bg=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 11, "bold")
        ).pack(side="left")

        buttons = tk.Frame(head, bg=self.BG)
        buttons.pack(side="right")

        ttk.Button(buttons, text="Очистити", style="Ghost.TButton", command=self._clear).pack(side="left", padx=3)
        ttk.Button(buttons, text="▶ Перевірити", style="Accent.TButton", command=self._run).pack(side="left", padx=(6, 0))

        box = tk.Frame(frame, bg=self.BORDER, bd=1)
        box.grid(row=1, column=0, sticky="nsew")
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)

        self.scrollbar = ttk.Scrollbar(box, orient="vertical")
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        self.editor = tk.Text(
            box,
            bg=self.IBKG,
            fg=self.TDIM,
            font=self.FMONO,
            wrap="word",
            relief="flat",
            bd=0,
            padx=12,
            pady=10,
            insertbackground=self.ACCENT,
            selectbackground=self.SEL,
            yscrollcommand=self.scrollbar.set,
            undo=True
        )
        self.editor.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.configure(command=self.editor.yview)
        self.editor.insert("1.0", self.PLACEHOLDER)

        self.editor.bind("<FocusIn>", self._focus_in)
        self.editor.bind("<FocusOut>", self._focus_out)

        for et in ET:
            self.editor.tag_configure(
                et.name,
                underline=True,
                foreground=self.checker.COLORS[et]
            )

    def _results(self, parent):
        frame = ttk.Frame(parent)
        frame.grid(row=0, column=1, sticky="nsew")
        frame.rowconfigure(2, weight=3)
        frame.rowconfigure(4, weight=2)
        frame.columnconfigure(0, weight=1)

        tk.Label(
            frame,
            text="Результати",
            bg=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 11, "bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.stats_frame = tk.Frame(frame, bg=self.BG)
        self.stats_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self._stats([])

        tree_frame = tk.Frame(frame, bg=self.BORDER, bd=1)
        tree_frame.grid(row=2, column=0, sticky="nsew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            tree_frame,
            columns=("type", "word", "fix"),
            show="headings",
            selectmode="browse"
        )

        columns = [
            ("type", "Тип", 120),
            ("word", "Фрагмент", 180),
            ("fix", "Виправлення", 180),
        ]

        for col, title, width in columns:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="w")

        tree_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<<TreeviewSelect>>", self._select_error)

        tk.Label(
            frame,
            text="Деталі",
            bg=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 11, "bold")
        ).grid(row=3, column=0, sticky="w", pady=(10, 4))

        details_frame = tk.Frame(frame, bg=self.CARD, highlightbackground=self.BORDER, highlightthickness=1)
        details_frame.grid(row=4, column=0, sticky="nsew")
        details_frame.rowconfigure(0, weight=1)
        details_frame.columnconfigure(0, weight=1)

        self.details = tk.Text(
            details_frame,
            bg=self.CARD,
            fg=self.TEXT,
            font=self.FSM,
            wrap="word",
            relief="flat",
            bd=0,
            padx=10,
            pady=8,
            state="disabled",
            selectbackground=self.SEL
        )
        self.details.grid(row=0, column=0, sticky="nsew")

        details_scroll = ttk.Scrollbar(details_frame, orient="vertical", command=self.details.yview)
        details_scroll.grid(row=0, column=1, sticky="ns")
        self.details.configure(yscrollcommand=details_scroll.set)

        self.counter_var = tk.StringVar(value="")
        tk.Label(
            frame,
            textvariable=self.counter_var,
            bg=self.BG,
            fg=self.TDIM,
            font=self.FSM
        ).grid(row=5, column=0, sticky="w", pady=(4, 0))

    def _statusbar(self):
        bar = tk.Frame(self, bg=self.PANEL, height=30)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self.status_var = tk.StringVar(value="Готово")
        tk.Label(
            bar,
            textvariable=self.status_var,
            bg=self.PANEL,
            fg=self.TDIM,
            font=self.FSM
        ).pack(side="left", padx=12, pady=5)

    def _stats(self, errors):
        for widget in self.stats_frame.winfo_children():
            widget.destroy()

        count = len(errors)
        color = "#2E7D32" if count == 0 else "#C62828"

        card = tk.Frame(
            self.stats_frame,
            bg=self.CARD,
            highlightbackground=self.BORDER,
            highlightthickness=1
        )
        card.pack(fill="x")

        tk.Label(
            card,
            text=str(count),
            bg=self.CARD,
            fg=color,
            font=("Segoe UI", 26, "bold")
        ).pack(side="left", padx=14, pady=6)

        tk.Label(
            card,
            text="помилок знайдено",
            bg=self.CARD,
            fg=self.TEXT,
            font=self.FUI
        ).pack(side="left")

        if errors:
            top = Counter(e.etype for e in errors).most_common(3)
            summary = ", ".join(f"{et.value}: {n}" for et, n in top)

            tk.Label(
                card,
                text=summary,
                bg=self.CARD,
                fg=self.TDIM,
                font=self.FSM
            ).pack(side="right", padx=12)

    def _get_text(self):
        if self.placeholder_active:
            return ""
        return self.editor.get("1.0", "end-1c")

    def _set_text(self, text):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.configure(fg=self.TEXT)
        self.placeholder_active = False

    def _run(self):
        text = self._get_text()

        if not text.strip():
            messagebox.showinfo("Порожній текст", "Введіть або відкрийте текст перед перевіркою.")
            return

        self.status_var.set("Перевіряю…")
        self.update_idletasks()

        self.errors = self.checker.check(text)

        self._stats(self.errors)
        self._fill_tree()
        self._highlight_errors()
        self._clear_details()

        self.counter_var.set(f"Усього знайдено: {len(self.errors)}")
        self.status_var.set(f"Перевірку завершено. Знайдено: {len(self.errors)}")

    def _fill_tree(self):
        self.tree.delete(*self.tree.get_children())

        for i, error in enumerate(self.errors):
            self.tree.insert(
                "",
                "end",
                iid=str(i),
                values=(error.etype.value, error.word, error.fix),
                tags=("even" if i % 2 == 0 else "odd",)
            )

        self.tree.tag_configure("even", background=self.CARD)
        self.tree.tag_configure("odd", background=self.ASOFT)

    def _highlight_errors(self):
        for et in ET:
            self.editor.tag_remove(et.name, "1.0", "end")

        for error in self.errors:
            start = f"{error.line}.{error.pos}"
            end = f"{error.line}.{error.pos + len(error.word)}"
            self.editor.tag_add(error.etype.name, start, end)

    def _select_error(self, _event=None):
        selected = self.tree.selection()

        if not selected:
            return

        idx = int(selected[0])

        if idx >= len(self.errors):
            return

        error = self.errors[idx]
        self.editor.see(f"{error.line}.{error.pos}")

        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join([
            f"Тип: {error.etype.value}",
            f"Фрагмент: «{error.word}»",
            "",
            f"Опис: {error.desc}",
            f"Правило: {error.rule}",
            f"Рекомендоване виправлення: «{error.fix}»",
        ]))
        self.details.configure(state="disabled")

    def _clear_details(self):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.configure(state="disabled")

    def _open(self):
        path = filedialog.askopenfilename(
            title="Відкрити файл",
            filetypes=[
                ("Текстові файли", "*.txt"),
                ("Усі файли", "*.*")
            ]
        )

        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as file:
                content = file.read()

            self._set_text(content)
            self.status_var.set(f"Файл завантажено: {os.path.basename(path)}")

        except Exception as exc:
            messagebox.showerror("Помилка відкриття файлу", str(exc))

    def _save_report(self):
        if not self.errors:
            messagebox.showinfo("Немає даних", "Спочатку виконайте перевірку.")
            return

        path = filedialog.asksaveasfilename(
            title="Зберегти звіт",
            defaultextension=".txt",
            filetypes=[("Текстові файли", "*.txt"), ("Усі файли", "*.*")]
        )

        if not path:
            return

        lines = []
        lines.append("ЗВІТ: ПОМИЛКИ У ВЖИВАННІ ВЕЛИКОЇ ЛІТЕРИ")
        lines.append("=" * 70)
        lines.append(f"Усього знайдено помилок: {len(self.errors)}")
        lines.append("")

        grouped = defaultdict(list)
        for error in self.errors:
            grouped[error.etype].append(error)

        for etype, items in grouped.items():
            lines.append("-" * 70)
            lines.append(f"{etype.value} — {ERROR_REGISTRY[etype]['name']}")
            lines.append(f"Кількість: {len(items)}")
            lines.append("-" * 70)

            for i, error in enumerate(items, 1):
                lines.append(f"{i}. Фрагмент: «{error.word}»")
                lines.append(f"   Опис:        {error.desc}")
                lines.append(f"   Правило:     {error.rule}")
                lines.append(f"   Виправлення: «{error.fix}»")
                lines.append("")

        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write("\n".join(lines))

            self.status_var.set(f"Звіт збережено: {os.path.basename(path)}")

        except Exception as exc:
            messagebox.showerror("Помилка збереження", str(exc))

    def _clear(self):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", self.PLACEHOLDER)
        self.editor.configure(fg=self.TDIM)
        self.placeholder_active = True

        self.errors = []
        self.tree.delete(*self.tree.get_children())
        self._stats([])
        self._clear_details()
        self.counter_var.set("")
        self.status_var.set("Готово")

    def _help(self):
        win = tk.Toplevel(self)
        win.title("Довідка")
        win.geometry("680x540")
        win.configure(bg=self.BG)
        win.grab_set()

        tk.Label(
            win,
            text="Типи помилок",
            bg=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 15, "bold")
        ).pack(pady=(18, 10))

        box = tk.Frame(win, bg=self.BG)
        box.pack(fill="both", expand=True, padx=18, pady=8)

        for et in ET:
            row = tk.Frame(
                box,
                bg=self.CARD,
                highlightbackground=self.BORDER,
                highlightthickness=1
            )
            row.pack(fill="x", pady=3)

            tk.Frame(row, bg=self.checker.COLORS[et], width=6).pack(side="left", fill="y")

            inner = tk.Frame(row, bg=self.CARD)
            inner.pack(side="left", fill="both", expand=True, padx=10, pady=7)

            tk.Label(
                inner,
                text=et.value,
                bg=self.CARD,
                fg=self.checker.COLORS[et],
                font=("Segoe UI", 10, "bold")
            ).pack(anchor="w")

            tk.Label(
                inner,
                text=ERROR_REGISTRY[et]["name"],
                bg=self.CARD,
                fg=self.TEXT,
                font=self.FSM
            ).pack(anchor="w")

        ttk.Button(win, text="Закрити", style="Ghost.TButton", command=win.destroy).pack(pady=14)

    def _focus_in(self, _event=None):
        if self.placeholder_active:
            self.editor.delete("1.0", "end")
            self.editor.configure(fg=self.TEXT)
            self.placeholder_active = False

    def _focus_out(self, _event=None):
        if not self.editor.get("1.0", "end-1c").strip():
            self.editor.insert("1.0", self.PLACEHOLDER)
            self.editor.configure(fg=self.TDIM)
            self.placeholder_active = True


# Запуск

if __name__ == "__main__":
    app = App()
    app.mainloop()
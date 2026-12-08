"""Open-vocabulary source phrases. No workshop-specific themes or synonym dictionary."""
import re
import unicodedata

UNASSIGNED = 'Unassigned'
AUTO_LABELS = {'', 'auto', 'automatic', 'unassigned', 'unresolved'}
TOKEN = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", re.UNICODE)
STOP = set('a an the and or but if then than of to for from in on at by with without as is are was were be been being this that these those it its we our us they their them you your i me my should must could would can will may might need needs use using used make making create creating protect adapt transform halt stop retain keep improve across into through so also only more less very some any each every all work working discussion table says said have has had do does did not no never dont don’t what how when where why there here about just because before after'.split())
SINGLE_STOP = set('shared independent public critical technical existing different current new important better next same another something really much many think want going getting well sure say get put take need'.split())


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split()).strip(' .,:;!?')


def automatic(label):
    return normalize(label or '') in AUTO_LABELS


def grounded(phrase, text):
    """Return a normalized label only when an entire source phrase supports it."""
    if not isinstance(phrase, str):
        return ''
    label = normalize(phrase)
    if not label or len(label) > 80 or len(TOKEN.findall(label)) > 8:
        return ''
    if not re.search(r'(?<!\w)' + re.escape(label) + r'(?!\w)', normalize(text)):
        return ''
    return label


def keywords(proposed, text):
    return sorted({label for phrase in proposed if (label := grounded(phrase, text))})[:4]


def phrases(text):
    """Bounded lexical fallback, local to one observation, including unseen vocabulary."""
    found = set()
    for sentence in re.split(r'[.!?;:\n]', text):
        words = TOKEN.findall(normalize(sentence))[:160]
        for size in (1, 2, 3):
            for n in range(len(words) - size + 1):
                part = words[n:n + size]
                if any(w in STOP or len(w) < 3 for w in part):
                    continue
                if size == 1 and (part[0] in SINGLE_STOP or len(part[0]) < 4):
                    continue
                phrase = ' '.join(part)
                if len(phrase) <= 65:
                    found.add(phrase)
                if len(found) >= 64:
                    return found
    return found

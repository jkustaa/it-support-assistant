"""Small bounded Finnish lookup rules shared with the browser catalog."""

import re

ENDINGS = "n a ä iä in an en tä ta t ni si mme nne sta stä ssa ssä lla llä lta ltä lle ksi na nä aan een iin ia illä illa ista istä issa issä anne ja jä yn yin yyn".split()
ENDINGS += [
    case + possessive
    for case in "sta stä ssa ssä lla llä lta ltä lle ksi issa issä illa illä".split()
    for possessive in ("ni", "si", "mme", "nne")
]
STEMS = {
    "kakkosnäytö": "näyttö",
    "lisänäytö": "näyttö",
    "selaime": "selain",
    "aktivointivirhee": "aktivointivirhe",
    "työposti": "sähköposti",
    "langattoma": "langaton",
    "langattom": "langaton",
    "sähköposte": "sähköposti",
    "kansio": "kansioon",
    "oikeuks": "käyttöoikeudet",
    "etäyhteyte": "etäyhteys",
    "tulostime": "tulostin",
    "tulostim": "tulostin",
    "tulostusjono": "tulostus",
    "näytö": "näyttö",
    "kuulokkei": "kuulokkeet",
    "kuulokkee": "kuulokkeet",
    "näppäimistö": "näppäimistö",
    "näppäimi": "näppäimet",
    "hiire": "hiiri",
    "käyttäjätili": "käyttäjätili",
    "levytila": "levytila",
    "vahvistuspyynnö": "vahvistuspyyntö",
    "etäyhteyde": "etäyhteys",
    "epäilyttävä": "epäilyttävä",
}
# Only unambiguous product or device words may be corrected automatically.
TYPO_TERMS = "mikrofoni kamera näyttö tulostin tulostus printteri kuulokkeet näppäimistö verkkolevy sähköposti outlook onedrive teams sharepoint intune windowsupdate webkamera".split()


def variants(articles):
    keys = {k for _, _, words, _ in articles for k in words.split()}
    roots = {key: key for key in keys if len(key) >= 4}
    roots.update(STEMS)
    roots = dict(sorted(roots.items()))
    return {
        root + suffix: term
        for root, term in roots.items()
        for suffix in ["", *ENDINGS]
        if root + suffix not in keys
    }


def _corrections():
    # Build once from the public dictionary. Never cache user queries.
    options = {}
    for target in TYPO_TERMS:
        for i in range(len(target)):
            for form in (
                target[:i] + target[i + 1 :],
                target[:i] + target[i : i + 2][::-1] + target[i + 2 :],
            ):
                if 5 <= len(form) <= 18:
                    options.setdefault(form, set()).add(target)
    return {
        word: next(iter(matches))
        for word, matches in options.items()
        if len(matches) == 1
    }


CORRECTIONS = _corrections()


def typo(word):
    return CORRECTIONS.get(word)


def terms(issue, aliases, phrases, forms):
    q = " ".join(issue.casefold().split())
    raw = set(re.findall(r"\w+", q))
    words = raw.copy()
    for word in raw:
        term = aliases.get(word) or forms.get(word) or typo(word)
        if term:
            words.add(term)
    words.update(term for phrase, term in phrases.items() if phrase in q)
    if "windows" in q and "päivit" in q:
        words.add("windowsupdate")
    return words


CLARIFY = [
    (
        ["ääni", "äänet", "ääniongelma", "ääntä"],
        "Kumpaan suuntaan ääni puuttuu?",
        ["Mikrofoni", "Kuulokkeet"],
    ),
    (["kuva", "kuvaa", "pimeä"], "Mistä kuva puuttuu?", ["Kamera", "Näyttö"]),
    (
        ["verkko", "netti", "yhteys", "yhteyttä"],
        "Mikä yhteys ei toimi?",
        ["Wi-Fi", "VPN"],
    ),
    (
        ["kirjautua", "sisäänpääsy"],
        "Mihin kirjautuminen pysähtyy?",
        ["Salasana", "Authenticator", "Entra"],
    ),
]


def clarify(query):
    words = set(re.findall(r"\w+", query.casefold()))
    for terms, question, labels in CLARIFY:
        if words.intersection(terms):
            return dict(answer=question, choices=labels, sources=[])
    return None

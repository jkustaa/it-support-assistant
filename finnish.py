"""Small bounded Finnish lookup rules shared with the browser catalog."""

import re

ENDINGS = "n a ä iä in an en tä ta t ni si mme nne sta stä ssa ssä lla llä lta ltä lle ksi na nä aan een iin ia illä illa ista istä issa issä anne".split()
STEMS = {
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


def typo(word):
    if not 5 <= len(word) <= 18:
        return None
    options = []
    for target in TYPO_TERMS:
        if len(target) == len(word):
            if any(
                word[:i] + word[i : i + 2][::-1] + word[i + 2 :] == target
                for i in range(len(word) - 1)
            ):
                options.append(target)
        elif len(target) == len(word) + 1 and any(
            target[:i] + target[i + 1 :] == word for i in range(len(target))
        ):
            options.append(target)
    return options[0] if len(options) == 1 else None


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

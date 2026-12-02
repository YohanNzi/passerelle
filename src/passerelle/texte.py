"""Petites fonctions de texte partagées."""
import re
import unicodedata


def sans_accents(texte: str) -> str:
    decompose = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in decompose if not unicodedata.combining(c))


def cle(texte) -> str:
    """Forme de comparaison : minuscules, sans accents, espaces simples."""
    if texte is None:
        return ""
    t = sans_accents(str(texte)).lower()
    t = re.sub(r"[^a-z0-9@.+]+", " ", t)
    return " ".join(t.split())


def propre(valeur) -> str:
    if valeur is None:
        return ""
    return " ".join(str(valeur).split())


def contient(texte_cle: str, expression: str) -> bool:
    """Vrai si l'expression (déjà en forme `cle`) apparaît comme mots entiers."""
    return re.search(rf"(?<![a-z0-9]){re.escape(expression)}(?![a-z0-9])", texte_cle) is not None

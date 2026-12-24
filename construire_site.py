"""Regénère docs/donnees.js à partir de promptgen.py : python3 construire_site.py"""
import json
from pathlib import Path

import promptgen as p


def donnees():
    valeurs = {"types": p.TYPES, "chatbot": p.instructions_chatbot(),
               "conseille": p.MODELE_CONSEILLE, "tailleMax": p.TAILLE_MAX}
    return "const DONNEES = " + json.dumps(valeurs, ensure_ascii=False, indent=1) + ";\n"


if __name__ == "__main__":
    Path(__file__).with_name("docs").joinpath("donnees.js").write_text(donnees(), encoding="utf-8")

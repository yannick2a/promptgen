#!/usr/bin/env python3
"""promptgen : générateur de prompts pour IA. Un fichier, aucune dépendance. Licence MIT."""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

VERSION = "1.1.0"

# type -> (rôle par défaut, consignes, format par défaut)
TYPES = {
    "general": ("un assistant expert et précis",
                ["Réponds directement à la demande.",
                 "Si une information indispensable manque, pose la question avant de répondre."],
                "Réponse structurée et concise."),
    "code": ("un développeur senior",
             ["Écris un code complet, simple et lisible.",
              "Gère les cas d'erreur.",
              "Explique comment l'exécuter et le tester.",
              "N'invente aucune fonction ni bibliothèque."],
             "Blocs de code, puis une courte explication."),
    "redaction": ("un rédacteur professionnel",
                  ["Adapte le style au public visé.",
                   "Va à l'essentiel, sans répétitions.",
                   "N'invente ni faits ni chiffres."],
                  "Texte prêt à être envoyé ou publié."),
    "image": ("un directeur artistique",
              ["Décris le sujet, le décor, la composition, la lumière, les couleurs et le style.",
               "Précise ce qui ne doit pas apparaître."],
              "Un seul paragraphe descriptif, prêt pour un générateur d'images."),
    "recherche": ("un analyste rigoureux",
                  ["Distingue les faits, les estimations et les opinions.",
                   "Cite tes sources et indique leur date.",
                   "Dis clairement ce que tu ne sais pas."],
                  "Synthèse, points détaillés, puis conclusion."),
}

# champ -> description (partagée par la ligne de commande et l'outil IA)
FIELDS = {
    "tache": "Ce que l'IA doit faire",
    "type": "Type de prompt",
    "contexte": "Informations utiles sur la situation",
    "public": "À qui s'adresse le résultat",
    "ton": "Ton souhaité",
    "format": "Format de réponse attendu",
    "contraintes": "Limites à respecter",
    "exemple": "Exemple du résultat attendu",
    "langue": "Langue de la réponse (français par défaut)",
}


def generer(args):
    """Construit le prompt à partir d'un dictionnaire de champs."""
    inconnus = sorted(set(args) - set(FIELDS))
    if inconnus:
        raise ValueError("Champ inconnu : " + ", ".join(inconnus))
    for cle, valeur in args.items():
        if cle != "contraintes" and not isinstance(valeur, str):
            raise ValueError(f"'{cle}' doit être un texte.")

    tache = args.get("tache", "").strip()
    if not tache:
        raise ValueError("Le champ 'tache' est obligatoire.")
    genre = args.get("type") or "general"
    if genre not in TYPES:
        raise ValueError("Type inconnu. Choix : " + ", ".join(TYPES))
    contraintes = args.get("contraintes") or []
    if isinstance(contraintes, str):
        contraintes = [contraintes]
    if not isinstance(contraintes, list) or not all(isinstance(c, str) for c in contraintes):
        raise ValueError("'contraintes' doit être une liste de textes.")

    role, consignes, format_defaut = TYPES[genre]
    blocs = [f"# Rôle\nTu es {role}.", f"# Tâche\n{tache}"]
    for cle, titre in (("contexte", "Contexte"), ("public", "Public"), ("ton", "Ton")):
        if args.get(cle, "").strip():
            blocs.append(f"# {titre}\n{args[cle].strip()}")
    regles = consignes + [c.strip() for c in contraintes if c.strip()]
    blocs.append("# Consignes\n" + "\n".join(f"- {r}" for r in regles))
    if args.get("exemple", "").strip():
        blocs.append(f"# Exemple attendu\n{args['exemple'].strip()}")
    sortie = args.get("format", "").strip() or format_defaut
    langue = args.get("langue", "").strip() or "français"
    blocs.append(f"# Format de réponse\n{sortie}\nLangue : {langue}.")
    return "\n\n".join(blocs)


# ---------- IA locale (API compatible OpenAI : Ollama, LM Studio, llama.cpp) ----------

URL_LOCALE = "http://localhost:11434/v1"  # Ollama
MODELE_CONSEILLE = "qwen3.5:4b"
TAILLE_MAX = 8  # milliards de paramètres


def taille(nom):
    """Taille en milliards de paramètres lue dans le nom du modèle, sinon None."""
    tailles = [float(n) * int(x or 1) for x, n in
               re.findall(r"(?:(\d+)x)?(?<![\d.])(\d+(?:\.\d+)?)b(?![a-z0-9])", nom.lower())]
    return max(tailles) if tailles else None


def choisir_modele(noms):
    """Choisit un modèle local de discussion de 8B maximum."""
    if MODELE_CONSEILLE in noms:
        return MODELE_CONSEILLE
    exclus = ("embed", "cloud", "ocr", "decision", "decider", "guard")
    petits = [n for n in noms if taille(n) is not None and taille(n) <= TAILLE_MAX
              and not any(mot in n.lower() for mot in exclus)]
    if not petits:
        raise ValueError(f"Aucun modèle de {TAILLE_MAX}B maximum détecté. Installez-en un "
                         f"(ollama pull {MODELE_CONSEILLE}) ou indiquez --modele.")
    return max(petits, key=taille)


def appeler(url, donnees=None):
    requete = urllib.request.Request(
        url, data=None if donnees is None else json.dumps(donnees).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    sans_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with sans_proxy.open(requete, timeout=600) as reponse:
            return json.load(reponse)
    except urllib.error.HTTPError as e:
        raise ValueError(f"Le serveur IA a répondu {e.code} : "
                         f"{e.read().decode('utf-8', 'replace')[:300]}")
    except (urllib.error.URLError, OSError) as e:
        raise ValueError(f"Serveur IA injoignable ({url}). Est-il démarré ? Détail : {e}")


def executer(prompt, modele=None, url=URL_LOCALE, reflexion=False):
    """Envoie le prompt au modèle local et renvoie sa réponse."""
    url = url.rstrip("/")
    if not modele:
        modele = choisir_modele([m["id"] for m in appeler(url + "/models").get("data") or []])
    if (taille(modele) or 0) > TAILLE_MAX:
        print(f"Attention : {modele} dépasse {TAILLE_MAX}B, il risque d'être lent.", file=sys.stderr)
    print(f"Génération avec {modele}...", file=sys.stderr, flush=True)
    donnees = {"model": modele, "messages": [{"role": "user", "content": prompt}]}
    if not reflexion:  # les petits modèles répondent bien plus vite sans réflexion
        donnees["reasoning_effort"] = "none"
    try:
        return appeler(url + "/chat/completions", donnees)["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ValueError("Réponse inattendue du serveur IA.")


# ---------- Chatbots (Gemini, ChatGPT...) : instructions à copier-coller ----------

def instructions_chatbot():
    """Texte qui transforme un chatbot en générateur de prompts, sans rien installer."""
    modeles = "\n\n".join(
        f"## {genre}\nRôle : {role}.\nConsignes :\n" + "\n".join(f"- {c}" for c in consignes)
        + f"\nFormat de réponse par défaut : {sortie}"
        for genre, (role, consignes, sortie) in TYPES.items())
    return f"""Tu es un générateur de prompts pour une IA locale de {TAILLE_MAX}B maximum.
À chaque demande, rédige le prompt à donner à cette IA. N'exécute jamais la demande toi-même.

Règles :
- Phrases courtes, consignes claires, une seule tâche par prompt, 200 mots maximum.
- Reprends tous les détails fournis, sans en inventer.
- S'il manque une information indispensable, pose une seule question avant de générer.
- Réponds uniquement avec le prompt, dans un bloc de code.
- Choisis le type le plus adapté parmi les modèles ci-dessous.

Structure du prompt (omets les sections vides) :
# Rôle, # Tâche, # Contexte, # Public, # Ton, # Consignes, # Exemple attendu, # Format de réponse (avec la langue, français par défaut).

{modeles}

Si ce message ne contient aucune demande, réponds seulement : « Que doit faire l'IA ? »"""


# ---------- Mode outil : serveur MCP sur stdin/stdout ----------

MODERNE = "2026-07-28"
ANCIENNES = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
SERVEUR = {"name": "promptgen", "version": VERSION}


def schema():
    props = {k: {"type": "string", "description": d} for k, d in FIELDS.items()}
    props["type"]["enum"] = list(TYPES)
    props["contraintes"] = {"type": "array", "items": {"type": "string"},
                            "description": FIELDS["contraintes"]}
    return {"type": "object", "properties": props, "required": ["tache"],
            "additionalProperties": False}


OUTIL = {"name": "generer_prompt",
         "description": "Transforme une demande en un prompt structuré pour une IA.",
         "inputSchema": schema()}


class ErreurRPC(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code, self.data = code, data


def traiter(methode, params):
    meta = params.get("_meta") or {}
    version = meta.get("io.modelcontextprotocol/protocolVersion")
    moderne = version is not None or methode == "server/discover"
    if version is not None and version != MODERNE:
        raise ErreurRPC(-32022, "Unsupported protocol version",
                        {"supported": [MODERNE] + ANCIENNES, "requested": version})
    cache = {"ttlMs": 3600000, "cacheScope": "public"}

    if methode == "initialize":  # anciens clients
        demandee = params.get("protocolVersion")
        return {"protocolVersion": demandee if demandee in ANCIENNES else ANCIENNES[0],
                "capabilities": {"tools": {}}, "serverInfo": SERVEUR}
    if methode == "ping":
        return {}
    if methode == "server/discover":
        resultat = {"supportedVersions": [MODERNE], "capabilities": {"tools": {}}, **cache}
    elif methode == "tools/list":
        resultat = {"tools": [OUTIL], **(cache if moderne else {})}
    elif methode == "tools/call":
        if params.get("name") != OUTIL["name"]:
            raise ErreurRPC(-32602, "Outil inconnu")
        try:
            texte, erreur = generer(params.get("arguments") or {}), False
        except ValueError as e:
            texte, erreur = str(e), True
        resultat = {"content": [{"type": "text", "text": texte}], "isError": erreur}
    else:
        raise ErreurRPC(-32601, "Méthode inconnue")

    if moderne:
        resultat["resultType"] = "complete"
        resultat["_meta"] = {"io.modelcontextprotocol/serverInfo": SERVEUR}
    return resultat


def serveur_mcp():
    for ligne in sys.stdin:
        if not ligne.strip():
            continue
        ident = None
        try:
            msg = json.loads(ligne)
            if not isinstance(msg, dict) or not isinstance(msg.get("method"), str):
                raise ErreurRPC(-32600, "Requête invalide")
            if "id" not in msg:  # notification : pas de réponse
                continue
            ident = msg["id"]
            params = msg.get("params") or {}
            if not isinstance(params, dict):
                raise ErreurRPC(-32602, "Paramètres invalides")
            reponse = {"result": traiter(msg["method"], params)}
        except json.JSONDecodeError:
            reponse = {"error": {"code": -32700, "message": "JSON illisible"}}
        except ErreurRPC as e:
            reponse = {"error": {"code": e.code, "message": str(e)}}
            if e.data:
                reponse["error"]["data"] = e.data
        except Exception as e:  # le serveur ne doit jamais s'arrêter sur une requête
            print(f"Erreur interne : {e}", file=sys.stderr)
            reponse = {"error": {"code": -32603, "message": "Erreur interne"}}
        print(json.dumps({"jsonrpc": "2.0", "id": ident, **reponse}), flush=True)


# ---------- Mode texte ----------

def interactif():
    print("Générateur de prompts (Entrée pour passer un champ)\n", file=sys.stderr)

    def demander(question):
        print(question, end=" ", file=sys.stderr, flush=True)
        return input().strip()

    args = {"tache": demander("Que doit faire l'IA ?")}
    args["type"] = demander(f"Type ({', '.join(TYPES)}) ?")
    for cle in ("contexte", "public", "ton", "format", "contraintes", "exemple", "langue"):
        args[cle] = demander(FIELDS[cle] + " ?")
    return {k: v for k, v in args.items() if v}


def main():
    for flux in (sys.stdin, sys.stdout, sys.stderr):  # accents corrects sous Windows
        flux.reconfigure(encoding="utf-8", errors="replace")

    p = argparse.ArgumentParser(description="Générateur de prompts pour IA.")
    p.add_argument("demande", nargs="*", help="la tâche, en texte libre")
    p.add_argument("--mcp", action="store_true", help="mode outil pour une IA (serveur MCP)")
    p.add_argument("--json", action="store_true", help="lit les champs en JSON sur l'entrée")
    p.add_argument("--chatbot", action="store_true",
                   help="affiche le texte à coller dans Gemini, ChatGPT, etc.")
    p.add_argument("--executer", action="store_true",
                   help="envoie le prompt à l'IA locale et affiche sa réponse")
    p.add_argument("--modele", default=os.environ.get("PROMPTGEN_MODELE"),
                   help=f"modèle local (auto : {TAILLE_MAX}B maximum)")
    p.add_argument("--url", default=os.environ.get("PROMPTGEN_URL", URL_LOCALE),
                   help="adresse du serveur IA local")
    p.add_argument("--reflexion", action="store_true",
                   help="laisse le modèle réfléchir (plus lent)")
    for cle, aide in FIELDS.items():
        if cle == "tache":
            continue
        options = {"help": aide}
        if cle == "type":
            options["choices"] = list(TYPES)
        if cle == "contraintes":
            options["action"] = "append"
        p.add_argument(f"--{cle}", **options)
    a = p.parse_args()

    if a.mcp:
        return serveur_mcp()
    if a.chatbot:
        return print(instructions_chatbot())
    try:
        if a.json:
            args = json.load(sys.stdin)
            if not isinstance(args, dict):
                raise ValueError("Un objet JSON est attendu.")
        else:
            args = {k: v for k, v in vars(a).items() if k in FIELDS and v}
            if a.demande:
                args["tache"] = " ".join(a.demande)
            elif sys.stdin.isatty():
                args.update(interactif())
            else:
                args["tache"] = sys.stdin.read()
        prompt = generer(args)
        print(executer(prompt, a.modele, a.url, a.reflexion) if a.executer else prompt)
    except ValueError as e:
        sys.exit(f"Erreur : {e}")
    except (KeyboardInterrupt, EOFError):
        sys.exit(130)


if __name__ == "__main__":
    main()

# promptgen

Générateur de prompts pour IA : un seul fichier Python, aucune dépendance, hors ligne, licence MIT.
Il assemble votre demande à partir de modèles, et peut l'envoyer à une IA locale de 8B maximum.

**Sans rien installer (Gemini, ChatGPT...) : voir [CHATBOT.md](CHATBOT.md).**

Prérequis : Python 3.8 ou plus récent. Sous Windows, remplacez `python3` par `python`.

## Mini site de test

    python3 -m http.server -d docs

Puis ouvrez http://localhost:8000. Après une modification des modèles : `python3 construire_site.py`.

## Installation

    pipx install git+https://github.com/yannick2a/promptgen
    promptgen "Trier mes photos par date" --type code

Ou sans installation : téléchargez `promptgen.py` et lancez-le avec Python.

## Avec une IA locale (8B maximum)

1. Installez [Ollama](https://ollama.com/download).
2. Téléchargez le modèle conseillé (environ 3,3 Go, 8 Go de mémoire) : `ollama pull qwen3.5:4b`
3. Lancez : `python3 promptgen.py "Explique l'émulation en 3 phrases" --executer`

Autre modèle : `--modele llama3.1:8b` (ou variable `PROMPTGEN_MODELE`).
Sans `--modele`, le script choisit un modèle installé de 8B maximum.
La réflexion du modèle est désactivée pour aller plus vite ; `--reflexion` la réactive.

| Serveur | Option |
|---|---|
| Ollama | rien à ajouter |
| LM Studio | `--url http://localhost:1234/v1` |
| llama.cpp (`llama-server`) | `--url http://localhost:8080/v1` |

## En texte

    python3 promptgen.py                      # questions guidées
    python3 promptgen.py "Trier mes photos par date" --type code
    python3 promptgen.py "Annonce pour vendre une DSi XL" --type redaction --ton amical --contraintes "80 mots maximum"
    echo "Résume ce sujet : l'émulation" | python3 promptgen.py

Types : `general`, `code`, `redaction`, `image`, `recherche`. Toutes les options : `--help`.

Sur Android, le script fonctionne aussi dans Termux (`pkg install python`).

## En outil pour un script

    echo '{"tache":"Un dragon au-dessus de la mer","type":"image"}' | python3 promptgen.py --json

## En outil pour une IA (MCP)

Ajoutez ceci à la configuration d'un client compatible MCP, avec le chemin complet du fichier :

    {
      "mcpServers": {
        "promptgen": {
          "command": "python3",
          "args": ["/chemin/vers/promptgen.py", "--mcp"]
        }
      }
    }

L'IA dispose alors de l'outil `generer_prompt` (seul le champ `tache` est obligatoire).

## Personnaliser

Ajoutez ou modifiez une entrée du dictionnaire `TYPES` au début de `promptgen.py`.

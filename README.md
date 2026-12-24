# promptgen

Générateur de prompts pour IA : un seul fichier Python, aucune dépendance, hors ligne, licence MIT.
Il assemble votre demande à partir de modèles (il n'appelle aucune IA).

Prérequis : Python 3.8 ou plus récent. Sous Windows, remplacez `python3` par `python`.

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

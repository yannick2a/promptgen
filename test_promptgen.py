import json
import subprocess
import sys
import unittest
from pathlib import Path

from promptgen import TYPES, generer

SCRIPT = str(Path(__file__).with_name("promptgen.py"))


def lancer(*options, entree=b""):
    return subprocess.run([sys.executable, SCRIPT, *options], input=entree,
                          capture_output=True, timeout=30)


class Tests(unittest.TestCase):
    def test_tous_les_types(self):
        for genre in TYPES:
            self.assertIn("Essai", generer({"tache": "Essai", "type": genre}))

    def test_erreurs(self):
        for args in ({}, {"tache": " "}, {"tache": "a", "type": "x"}, {"tache": 1},
                     {"tache": "a", "autre": "b"}, {"tache": "a", "contraintes": [1]}):
            with self.assertRaises(ValueError):
                generer(args)

    def test_texte_et_accents(self):
        r = lancer("Résumer l'émulation", "--contraintes", "court")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Résumer l'émulation", r.stdout.decode("utf-8"))

    def test_json(self):
        r = lancer("--json", entree=b'{"tache":"Essai","type":"code"}')
        self.assertEqual(r.returncode, 0)
        self.assertNotEqual(lancer("--json", entree=b"{").returncode, 0)

    def test_mcp(self):
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"_meta": meta}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "generer_prompt", "arguments": {"tache": "été"}}},
        ]
        entree = b"\xff\n" + "".join(json.dumps(m) + "\n" for m in messages).encode()
        r = lancer("--mcp", entree=entree)
        reponses = [json.loads(ligne) for ligne in r.stdout.splitlines()]
        self.assertEqual([x["id"] for x in reponses], [None, 1, 2, 3])
        self.assertEqual(reponses[2]["result"]["resultType"], "complete")
        self.assertIn("été", reponses[3]["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()

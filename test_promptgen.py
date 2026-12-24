import json
import shutil
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from promptgen import TYPES, choisir_modele, generer, instructions_chatbot, taille
from construire_site import donnees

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

    def test_chatbot_a_jour(self):
        fichier = Path(__file__).with_name("CHATBOT.md").read_text(encoding="utf-8")
        self.assertIn(instructions_chatbot(), fichier)

    def test_site_a_jour(self):
        fichier = Path(__file__).with_name("docs") / "donnees.js"
        self.assertEqual(fichier.read_text(encoding="utf-8"), donnees())

    @unittest.skipUnless(shutil.which("node"), "Node.js absent")
    def test_site_meme_resultat(self):
        cas = [{"tache": " été ", "type": g, "ton": "amical", "contraintes": ["court", " "],
                "langue": "anglais", "contexte": "x", "exemple": "y"} for g in TYPES]
        js = ("const fs=require('fs');const d=process.argv[1];"
              "eval(fs.readFileSync(d+'/donnees.js','utf8').replace('const DONNEES','globalThis.DONNEES'));"
              "const g=require(d+'/generateur.js');"
              "process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(g)))")
        dossier = str(Path(__file__).with_name("docs").resolve())
        r = subprocess.run(["node", "-e", js, dossier], input=json.dumps(cas).encode(),
                           capture_output=True, timeout=30, check=True)
        self.assertEqual(json.loads(r.stdout), [generer(c) for c in cas])

    def test_taille(self):
        for nom, attendu in (("qwen3.5:4b", 4), ("llama3.1:8b", 8), ("qwen3.5:0.8b", .8),
                             ("qwen4:35b-a3b", 35), ("mixtral:8x7b", 56), ("gemma4:e4b", 4),
                             ("mistral:latest", None)):
            self.assertEqual(taille(nom), attendu, nom)

    def test_choix_modele(self):
        self.assertEqual(choisir_modele(["llama3.1:8b", "qwen3.5:4b"]), "qwen3.5:4b")
        self.assertEqual(choisir_modele(["qwen3:14b", "llama3.2:3b", "llama3.1:8b",
                                         "qwen3-embedding:8b"]), "llama3.1:8b")
        with self.assertRaises(ValueError):
            choisir_modele(["qwen3:14b"])

    def test_execution_sur_faux_serveur(self):
        recu = []

        class Faux(BaseHTTPRequestHandler):
            def repondre(self, objet):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(objet).encode())

            def do_GET(self):
                self.repondre({"data": [{"id": "llama3.2:3b"}]})

            def do_POST(self):
                recu.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.repondre({"choices": [{"message": {"content": "réponse été"}}]})

            def log_message(self, *_):
                pass

        serveur = HTTPServer(("127.0.0.1", 0), Faux)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        try:
            r = lancer("Essai", "--executer", "--url",
                       f"http://127.0.0.1:{serveur.server_port}/v1")
        finally:
            serveur.shutdown()
            serveur.server_close()
        self.assertEqual(r.stdout.decode("utf-8").strip(), "réponse été")
        self.assertEqual(recu[0]["model"], "llama3.2:3b")


if __name__ == "__main__":
    unittest.main()

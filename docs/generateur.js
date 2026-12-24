// Même assemblage que la fonction generer() de promptgen.py (vérifié par les tests).
function generer(a) {
  const v = (cle) => (a[cle] || "").trim();
  const tache = v("tache");
  if (!tache) return "";
  const [role, consignes, formatDefaut] = DONNEES.types[a.type || "general"];
  const blocs = [`# Rôle\nTu es ${role}.`, `# Tâche\n${tache}`];
  for (const [cle, titre] of [["contexte", "Contexte"], ["public", "Public"], ["ton", "Ton"]])
    if (v(cle)) blocs.push(`# ${titre}\n${v(cle)}`);
  const regles = consignes.concat((a.contraintes || []).map((c) => c.trim()).filter(Boolean));
  blocs.push("# Consignes\n" + regles.map((r) => `- ${r}`).join("\n"));
  if (v("exemple")) blocs.push(`# Exemple attendu\n${v("exemple")}`);
  blocs.push(`# Format de réponse\n${v("format") || formatDefaut}\nLangue : ${v("langue") || "français"}.`);
  return blocs.join("\n\n");
}
if (typeof module !== "undefined") module.exports = generer;

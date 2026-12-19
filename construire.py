#!/usr/bin/env python3
"""Construit l'encyclopédie.

  python3 construire.py          -> public/   (site à publier) et apercu/index.html (une seule page)

La construction échoue si un paragraphe, une puce ou une ligne de tableau n'a ni source ni mention.
Une page dont l'en-tête contient "libre: oui" (À propos) n'est pas contrôlée.
"""
import csv, datetime, html, re, shutil, sys
from pathlib import Path
import markdown, yaml

ICI = Path(__file__).parent
D, P = ICI / "contenu/donnees", ICI / "contenu/pages"
lire = lambda n: yaml.safe_load((D / n).read_text("utf8"))
SRC, CLUBS, CHRONO = map(lire, ("sources.yaml", "clubs.yaml", "chronologie.yaml"))
ASSO = list(csv.DictReader((D / "associations.csv").open(encoding="utf8"), delimiter="|"))
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
NOM = "Lacrosse en France"
DEPOT = (ICI / "depot.txt").read_text("utf8").strip() if (ICI / "depot.txt").exists() else ""  # compte/depot GitHub
erreurs, servies = [], set()
e = html.escape

def jour(s):
    a, m, j = map(int, str(s).split("-"))
    return f"{'1er' if j == 1 else j} {MOIS[m-1]} {a}"

PAR_ANNONCE = {str(a["annonce"]): a for a in ASSO}
def source(cle):
    if cle.startswith("jo:"):
        a = PAR_ANNONCE.get(cle[3:])
        if not a: return None
        return dict(titre=f"{a['titre']}, {a['type'].lower()} déclarée le {jour(a['declaration'])}", editeur="Journal officiel (associations)",
                    url=f"https://www.journal-officiel.gouv.fr/pages/associations-detail-annonce/?q.id=id:{cle[3:]}", lu=datetime.date(2026, 12, 19))
    return SRC.get(cle)

MENTIONS = {"c": ("À confirmer", "Aucune source solide pour le moment", "doute"),
            "club": ("Déclaré par le club", "Seul le club concerné l'affirme", "club"),
            "x": ("Sources contradictoires", "Les sources ne disent pas la même chose", "contra")}
BALISE = re.compile(r"\s*\[(?:(s|jo|t):([^\]]+)|(c|club|x))\]")

class Page:
    def __init__(s, pid, titre, resume="", rubrique=""):
        s.id, s.titre, s.resume, s.rubrique, s.refs, s.corps = pid, titre, resume, rubrique, [], ""
    def balises(s, t):
        def r(m):
            genre, val, mention = m.groups()
            if mention:
                n, aide, k = MENTIONS[mention]
                return f' <span class="m {k}" title="{aide}">{n}</span>'
            if genre == "t": return f' <span class="m temoin" title="Témoignage">Témoignage : {e(val)}</span>'
            cle = val if genre == "s" else "jo:" + val
            src = source(cle)
            if not src: erreurs.append(f"{s.id} : source inconnue « {cle} »"); return ""
            servies.add(cle)
            if cle not in s.refs: s.refs.append(cle)
            n = s.refs.index(cle) + 1
            aide = e(f"{src['titre']} ({src['editeur']})")
            return f'<sup><a href="{e(src["url"])}" title="{aide}" rel="noopener">{n}</a></sup>' if src["url"] else f'<sup title="{aide}">{n}</sup>'
        return BALISE.sub(r, t)
    def controle(s, bloc, ou=""):
        if bloc.strip() and not BALISE.search(bloc): erreurs.append(f"{s.id} {ou}: ni source ni mention -> {bloc.strip()[:90]}")
    def sources(s):
        if not s.refs: return ""
        li = ""
        for c in s.refs:
            x = source(c); t = f'<a href="{e(x["url"])}" rel="noopener">{e(x["titre"])}</a>' if x["url"] else e(x["titre"])
            li += f'<li>{t}, {e(x["editeur"])}. Consulté le {jour(x["lu"])}.{" " + e(x["note"]) if x.get("note") else ""}</li>'
        return f'<section class="sources"><h2>Sources</h2><ol>{li}</ol></section>'

md = lambda t: markdown.markdown(t, extensions=["tables", "sane_lists"])
def tableaux(h): return h.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
lien = lambda h: re.sub(r'href="([a-z0-9-]+)"', r'href="\1.html"', h)

def terrain():
    joueurs = [(21,18),(25,8),(25,28),(31,13),(31,24)]
    adv = [(17.5,16),(21.5,10.5),(22,25.5),(27.5,15.5),(28,22)]
    but = lambda x, d: f'<circle cx="{x}" cy="18" r="3"/><path class="but" d="M{x} 17.085V18.915L{x-d*1.9} 18Z"/>'
    return ('<svg class="terrain" viewBox="-3 -3 76 45" role="img" aria-label="Terrain de sixes vu de dessus, 70 mètres sur 36, avec les cotes du règlement">'
            '<g class="lignes"><rect x="0" y="0" width="70" height="36"/><path d="M35 0V36"/><circle cx="35" cy="18" r="5"/>' + but(10,1) + but(60,-1) +
      '<path d="M30 36v4M40 36v4"/></g><circle class="pt" cx="35" cy="18" r=".35"/><circle class="pt" cx="33" cy="31" r=".35"/><circle class="pt" cx="37" cy="31" r=".35"/>'
      '<g class="j1">' + "".join(f'<circle cx="{x}" cy="{y}" r="1"/>' for x,y in joueurs) + '<circle cx="58" cy="18" r="1"/></g>'
      '<g class="j2">' + "".join(f'<circle cx="{x}" cy="{y}" r="1"/>' for x,y in adv) + '<circle cx="12" cy="18" r="1"/></g>'
      '<circle class="balle" cx="26.4" cy="27.2" r=".5"/>'
      '<g class="cotes"><text x="35" y="-.9" text-anchor="middle">70 m</text><text x="71.6" y="18" text-anchor="middle" transform="rotate(90 71.6 18)">36 m</text>'
      '<path d="M35.6 2.6H59.4"/><text x="47.5" y="2" text-anchor="middle">25 m jusqu’au but</text><text x="60" y="24" text-anchor="middle">Zone du gardien</text><text x="60" y="26.4" text-anchor="middle">3 m de rayon</text>'
      '<text x="41.2" y="39" text-anchor="start">Zone de remplacement</text></g></svg>')

pages = {}
ajoute = lambda p: pages.__setitem__(p.id, p)

# Pages rédigées
RUB = {"regles": "Règles", "championnats": "Championnats", "boxmania": "Championnats", "histoire": "Histoire", "anciens": "Clubs", "glossaire": "Repères", "a-propos": "À propos"}
for f in sorted(P.glob("*.md")):
    _, tete, corps = f.read_text("utf8").split("---\n", 2)
    t = yaml.safe_load(tete)
    pid = f.stem.replace("regles-index", "regles")
    p = Page(pid, t["titre"], t["resume"], RUB.get(pid.split("-")[0], RUB.get(pid, "")))
    if not t.get("libre"):
        for bloc in re.split(r"\n\s*\n", corps):
            lignes = bloc.strip().split("\n")
            if bloc.lstrip().startswith("#") : continue
            if lignes[0].startswith("|"):
                for l in lignes[2:]: p.controle(l, "(tableau) ")
            elif lignes[0].startswith("- "):
                for l in lignes: p.controle(l, "(puce) ")
            else: p.controle(bloc)
    corps = corps.replace("CONTACT", f"Le plus simple est d'ouvrir un message sur [la page du projet](https://github.com/{DEPOT}/issues)." if DEPOT else "")
    p.corps = (f'<figure class="pleine">{terrain()}<figcaption>Schéma à l’échelle, dessiné d’après les cotes du règlement.</figcaption></figure>' if t.get("terrain") else "") + tableaux(lien(md(p.balises(corps))))
    ajoute(p)

# Fiches club
CHAMPS = [("officiel","Nom officiel"),("creation","Création"),("embleme","Emblème"),("couleurs","Couleurs"),("pratique","Pratique"),("lieu","Entraînement")]
CLUBS.sort(key=lambda c: c["ville"].replace("É","E"))
for c in CLUBS:
    p = Page("club-" + c["id"], c["nom"], c["ville"], "Clubs")
    dl = f'<div><dt>Ville</dt><dd>{p.balises(e(c["ville"], False) + " [s:afl-clubs]")}</dd></div>'
    for k, n in CHAMPS:
        p.controle(c[k], f"({k}) "); dl += f"<div><dt>{n}</dt><dd>{p.balises(c[k])}</dd></div>"
    if c["palmares"]:
        for l in c["palmares"]: p.controle(l[3], "(palmarès) ")
        pal = '<div class="scroll"><table><thead><tr><th>Saison</th><th>Compétition</th><th>Résultat</th></tr></thead><tbody>' + "".join(
            f"<tr><td>{a}</td><td>{b}</td><td>{p.balises(r + ' ' + s)}</td></tr>" for a, b, r, s in c["palmares"]) + "</tbody></table></div>"
    else: pal = f'<p>{p.balises("Aucun résultat publié dans les sources consultées. [c]")}</p>'
    for b in re.split(r"\n\s*\n", c["histoire"]): p.controle(b, "(histoire) ")
    li = "".join(f'<li><a href="{e(u)}" rel="noopener">{n}</a></li>' for n, u in c["liens"].items()) or "<li>Aucun lien officiel trouvé.</li>"
    p.corps = (f'<dl class="fiche">{dl}</dl><h2>Histoire</h2>{lien(md(p.balises(c["histoire"])))}<h2>Palmarès</h2>{pal}<h2>Liens officiels</h2><ul class="liens">{li}</ul>'
               f'<aside class="manque"><h2>Ce qu’il reste à trouver</h2><ul>{"".join(f"<li>{q}</li>" for q in c["questions"])}</ul><p>Fiche non relue par le club.</p></aside>')
    ajoute(p)

p = Page("clubs", "Les clubs", "Douze clubs sont listés par France Lacrosse en 2026. Ils sont rangés ici par ville.", "Clubs")
lignes = "".join(f'<tr><td><a href="club-{c["id"]}.html">{c["ville"]}</a></td><td>{c["nom"]}</td><td>{p.balises(re.split(r" ;", c["creation"])[0])}</td></tr>' for c in CLUBS)
p.corps = (f'<p>{p.balises("La liste suit celle de France Lacrosse. [s:afl-clubs] Les dates viennent surtout du Journal officiel : elles indiquent la déclaration de l’association, pas toujours le premier entraînement.")}</p>'
           f'<div class="scroll"><table><thead><tr><th>Ville</th><th>Club</th><th>Création</th></tr></thead><tbody>{lignes}</tbody></table></div>'
           '<p>D’autres associations ont existé ou existent hors de cette liste : voir <a href="anciens-clubs.html">les anciens clubs et autres groupes</a> ou <a href="associations.html">toutes les associations déclarées</a>.</p>')
ajoute(p)

# Registre complet
p = Page("associations", "Toutes les associations déclarées", "Les associations de lacrosse parues au Journal officiel depuis 2008, de la plus récente à la plus ancienne.", "Clubs")
fin = {a["rna"]: a for a in ASSO if a["type"] == "Dissolution"}
lg = ""
for a in sorted((a for a in ASSO if a["type"] == "Création"), key=lambda a: a["declaration"], reverse=True):
    f = fin.get(a["rna"]) if a["rna"] else None
    lg += f'<tr><td>{e(a["titre"])}</td><td>{e(a["commune"] or "")}</td><td>{p.balises(jour(a["declaration"]) + " [jo:%s]" % a["annonce"])}</td><td>{p.balises(jour(f["declaration"]) + " [jo:%s]" % f["annonce"]) if f else "Aucune parue"}</td></tr>'
p.corps = (f'<p>{len([a for a in ASSO if a["type"]=="Création"])} créations et {len(fin)} dissolutions trouvées en cherchant « lacrosse » dans les annonces. Une association sans dissolution publiée peut très bien ne plus avoir d’activité.</p>'
           f'<div class="scroll"><table><thead><tr><th>Association</th><th>Commune</th><th>Création</th><th>Dissolution</th></tr></thead><tbody>{lg}</tbody></table></div>'
           f'<p>{p.balises("Un club de Besançon, créé en 2017 selon le site d’Orléans, n’apparaît pas dans cette recherche. [s:orleans-besancon]")}</p>')
ajoute(p)

# Chronologie
p = Page("chronologie", "Chronologie", "Du Parc des Princes en 1913 à l’Europe de 2026, les dates vérifiées et celles qui font débat.", "Histoire")
evts = [dict(x, date=str(x["date"])) for x in CHRONO]
for x in evts: p.controle(x["texte"], "(chronologie) ")
evts += [dict(date=str(a["declaration"]), quand=jour(a["declaration"]), texte=f'{"Déclaration" if a["type"]=="Création" else "Dissolution"} de l’association {e(a["titre"])}, à {e(a["commune"])}. [jo:{a["annonce"]}]', petit=True) for a in ASSO]
h, an = "", None
for x in sorted(evts, key=lambda x: x["date"]):
    if x["date"][:4] != an:
        h += ("</ol>" if an else "") + f'<h2>{x["date"][:4]}</h2><ol class="frise">'; an = x["date"][:4]
    h += f'<li{" class=petit" if x.get("petit") else ""}><b>{x["quand"]}</b> {p.balises(x["texte"])}</li>'
p.corps = h + "</ol>"
ajoute(p)

# Accueil
ac = Page("index", NOM, "L’encyclopédie libre et sourcée du lacrosse français.")
ac.corps = (f'<section class="hero"><div><h1>Lacrosse en France</h1><p>Règles, clubs, palmarès : ce que l’on sait, d’où on le tient, et ce qui reste à confirmer.</p></div>{terrain()}</section>'
  '<section class="portes"><a href="regles.html"><h2>Comprendre le jeu</h2><p>Sixes, field, box, et les règles propres au championnat de France.</p></a>'
  '<a href="clubs.html"><h2>Trouver un club</h2><p>Douze fiches bâties sur le même modèle, d’Angers à Troyes.</p></a>'
  '<a href="championnats.html"><h2>Suivre le championnat</h2><p>Le palmarès depuis 2013, et les saisons dont on ne sait rien.</p></a>'
  '<a href="equipes.html"><h2>Suivre les Bleus</h2><p>Dix-huit ans de tournois, adversaire par adversaire.</p></a>'
  '<a href="histoire.html"><h2>Remonter le temps</h2><p>Une démonstration au Parc des Princes en 1913, puis le vrai départ à Lille en 2006.</p></a>'
  '<a href="anciens-clubs.html"><h2>Retrouver un ancien club</h2><p>Haveurs, Squales, Bûcherons : les équipes qui ont compté.</p></a></section>'
  '<section class="avenir"><h2>Aidez à compléter</h2><p>Il manque surtout des documents sur les années 2015 à 2023 : résultats, photos, souvenirs de joueurs.</p><p><a href="a-propos.html">Comment les faits sont vérifiés</a></p></section>')
ajoute(ac)

if erreurs:
    print("CONSTRUCTION ARRÊTÉE"); print(*erreurs, sep="\n"); sys.exit(1)

CSS = (ICI / "statique/style.css").read_text("utf8")
NAV = [("regles","Règles"),("clubs","Clubs"),("championnats","Championnats"),("equipes","Équipes de France"),("histoire","Histoire"),("glossaire","Glossaire"),("a-propos","À propos")]
SOUS = {"Règles": [("regles","Vue d’ensemble"),("regles-sixes","Sixes"),("regles-afl","Règles AFL"),("regles-equipement","Équipement"),("regles-field-box","Field et box")],
        "Championnats": [("championnats","Championnat de France"),("boxmania","Boxmania")], "Histoire": [("histoire","Récit"),("chronologie","Chronologie")]}
RACINE = {"Règles": "regles", "Clubs": "clubs", "Championnats": "championnats", "Histoire": "histoire"}
def article(p):
    if p.id == "index": return p.corps
    sous = SOUS.get(p.rubrique); s = ""
    if sous: s = '<nav class="sous scroll" aria-label="Dans cette rubrique">' + "".join(f'<a href="{i}.html"{" aria-current=page" if i==p.id else ""}>{n}</a>' for i,n in sous) + "</nav>"
    elif p.id.startswith("club-") or p.id in ("associations", "anciens-clubs"): s = '<nav class="sous scroll"><a href="clubs.html">Tous les clubs</a></nav>'
    return f'<article>{s}<h1>{p.titre}</h1><p class="chapo">{p.resume}</p>{p.corps}{p.sources()}</article>'
def entete(pid, rub):
    cur = RACINE.get(rub, pid)
    return (f'<header class="tete"><a class="marque" href="index.html">{NOM}</a><nav class="scroll" aria-label="Rubriques">' +
            "".join(f'<a href="{i}.html"{" aria-current=page" if i==cur else ""}>{n}</a>' for i,n in NAV) + "</nav></header>")
PIED = '<footer><p>Projet personnel et bénévole, indépendant de l’AFL et des clubs. <a href="a-propos.html">Méthode et lien d’intérêt</a></p></footer>'
META = '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'

pub = ICI / "public"; shutil.rmtree(pub, ignore_errors=True); pub.mkdir()
shutil.copytree(ICI / "statique", pub, dirs_exist_ok=True)
for p in pages.values():
    t = NOM if p.id == "index" else f"{p.titre} | {NOM}"
    (pub / f"{p.id}.html").write_text(f'<!DOCTYPE html><html lang="fr"><head>{META}<title>{t}</title><meta name="description" content="{e(p.resume)}"><link rel="stylesheet" href="style.css"></head><body>{entete(p.id,p.rubrique)}<main>{article(p)}</main>{PIED}</body></html>', "utf8")

# Aperçu : toutes les pages dans un seul fichier, navigation par ancre
ap = ICI / "apercu"; shutil.rmtree(ap, ignore_errors=True); ap.mkdir(); shutil.copytree(ICI / "statique", ap, dirs_exist_ok=True)
anc = lambda h: re.sub(r'href="([a-z0-9-]+)\.html"', lambda m: f'href="#{m[1] if m[1]!="index" else "accueil"}"', h)
corps = "".join(f'<div class="vue" id="v-{p.id}" data-t="{e(p.titre)}" data-r="{RACINE.get(p.rubrique,p.id)}"{"" if p.id=="index" else " hidden"}>{article(p)}</div>' for p in pages.values())
JS = """{const go=()=>{const k=location.hash.slice(1)||'accueil',v=document.getElementById('v-'+(k==='accueil'?'index':k));if(!v)return;
document.querySelectorAll('.vue').forEach(x=>x.hidden=x!==v);document.querySelectorAll('.tete nav a').forEach(a=>{a.hash.slice(1)===v.dataset.r?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current')});scrollTo(0,0)};
addEventListener('hashchange',go);go()}"""
(ap / "index.html").write_text(f'<!DOCTYPE html><html lang="fr"><head>{META}<title>{NOM}</title><meta name="claude:search" content="Encyclopédie en français du lacrosse en France : règles du sixes, field et box, fiches des douze clubs, palmarès, chronologie, glossaire et sources. On y navigue par rubrique comme dans un wiki."><link rel="stylesheet" href="style.css"></head><body>{anc(entete("index",""))}<main>{anc(corps)}</main>{anc(PIED)}<script>{JS}</script></body></html>', "utf8")
inutiles = sorted(set(SRC) - servies)
print(f"{len(pages)} pages, {len(servies)} sources citées.", f"Sources non utilisées : {', '.join(inutiles)}" if inutiles else "")

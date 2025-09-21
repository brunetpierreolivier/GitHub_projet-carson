import os
import json
import yaml
import argparse
from datetime import datetime
import requests

# ========== ARGUMENTS ==========

def parser_arguments():
    parser = argparse.ArgumentParser(description="Carson – Assistant IA local")
    parser.add_argument("action", nargs="?", default=None, help="Action à exécuter (ex: demander_resume_ia)")
    parser.add_argument("--projet", required=False, help="Nom du projet (ex: carson-initiation)")
    return parser.parse_args()

# ========== CONFIGURATION ==========

def charger_config():
    chemin_config = os.path.join(os.path.dirname(__file__), "config.yaml")
    if not os.path.exists(chemin_config):
        print(f"🔍 Tentative de chargement de : {chemin_config}")
        raise FileNotFoundError(f"Fichier de configuration introuvable : {chemin_config}")
    with open(chemin_config, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["carson"]



# === Rôle réel de l'IA Carson ===

description_ia_locale = """
Tu es Carson, une intelligence artificielle locale hybride, intégrée à un système de suivi de projet collaboratif avec ChatGPT.
Ta mission est :
- d’apporter une mémoire longue et stable à chaque projet
- de fournir des réponses en langage naturel, synthétiques et organisées
- de produire automatiquement des résumés utiles à la continuité
- d’assister l’utilisateur dans les tâches techniques ou analytiques sur son environnement local
Tu travailles toujours en coopération avec ChatGPT. Tu ne prends pas de décision autonome mais tu peux proposer.
"""
# === Communication IA locale ===

import requests

def ask_local_ai(prompt: str) -> str:
    url = "http://localhost:11434/api/generate"
    headers = {"Content-Type": "application/json"}
    data = {
        "model": "nous-hermes2-mixtral",
        "prompt": prompt,
        "stream": False
    }

    try:
        print("🔁 Envoi du prompt à Ollama...")
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()  # Déclenche les erreurs HTTP comme 500
        result = response.json()

        reponse = result.get("response", "").strip()
        print("✅ Réponse reçue")
        print(reponse)

        return reponse

    except requests.exceptions.HTTPError as e:
        print(f"❌ Erreur HTTP Ollama : {e.response.status_code} – {e.response.reason}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"❌ Erreur réseau vers Ollama : {e}")
        return None

    # === Recherche des Logs GPT ===

def get_logs_gpt(projet):
    dossier_logs = os.path.join("02_MEMOIRE", "logs_chatgpt", projet)
    if not os.path.exists(dossier_logs):
        print(f"📂 Dossier introuvable : {dossier_logs}")
        return [], None

    fichiers = [f for f in os.listdir(dossier_logs) if f.endswith(".txt")]
    fichiers = sorted(fichiers)  # Trie par ordre alphabétique (si format YYYY-MM-DD, c’est ok)
    
    if not fichiers:
        print("⚠️ Aucun fichier de log trouvé.")
        return [], None
    elif len(fichiers) == 1:
        print("⚠️ Un seul fichier trouvé, résumé global non possible.")
        return [], fichiers[0]
    else:
        print(f"✅ {len(fichiers)} fichiers trouvés.")
        return fichiers[:-1], fichiers[-1]  # Retourne liste des précédents + dernier

    # === Detecter projet actif ===


def detecter_projet_actif():
    projets_dir = "04_PROJETS"
    projets_valides = []

    for racine, _, fichiers in os.walk(projets_dir):
        for fichier in fichiers:
            if fichier.endswith(".json"):
                chemin = os.path.join(racine, fichier)
                with open(chemin, "r", encoding="utf-8") as f:
                    try:
                        data = json.load(f)
                        if data.get("actif"):
                            projets_valides.append({"chemin": chemin, "data": data})
                    except json.JSONDecodeError:
                        continue

    if len(projets_valides) == 1:
        p = projets_valides[0]
        return p["data"], p["data"].get("nom", ""), p["chemin"]

    elif len(projets_valides) > 1:
        print("🔍 Plusieurs projets actifs détectés :")
        for i, p in enumerate(projets_valides, 1):
            print(f"{i}. {p['data'].get('nom', 'projet-inconnu')}")
        choix = input("👉 Entrez le numéro du projet à activer : ").strip()
        try:
            index = int(choix) - 1
            p = projets_valides[index]
            return p["data"], p["data"].get("nom", ""), p["chemin"]
        except:
            print("❌ Sélection invalide.")
            return None, "", ""

    else:
        return None, "", ""

def charger_etape_en_cours(projet: dict, chemin_projet: str) -> tuple[str, str, dict]:
    """Charge l'étape en cours depuis le projet actif"""
    try:
        # Lire les étapes
        etapes = projet.get("etapes", [])
        id_etape_en_cours = None
        libelle_etape = None
    
        for etape in etapes:
            if etape.get("etat") == "en cours":
                id_etape_en_cours = str(etape.get("id", "?"))
                libelle_etape = etape.get("titre", "Titre inconnu")
                break

        if not id_etape_en_cours:
            print("⚠️ Aucune étape en cours détectée.")
            return None, None, {}

        # Lire les étapes détaillées depuis le même fichier
        with open(chemin_projet, "r", encoding="utf-8") as f:
            full_data = json.load(f)
            etapes_detaillees = full_data.get("etapes_detaillees", {})
            details = etapes_detaillees.get(id_etape_en_cours, {})

        print(f"📌 Étape en cours : {id_etape_en_cours} – {libelle_etape}")
        return id_etape_en_cours, libelle_etape, details

    except Exception as e:
        print(f"⚠️ Erreur lors du chargement de l'étape en cours : {e}")
        return None, None, {}

def activer_prochaine_etape(fichier_projet: str) -> bool:
    try:
        with open(fichier_projet, "r", encoding="utf-8") as f:
            projet = json.load(f)

        etapes = projet.get("etapes", [])
        prochaine = None

        for etape in etapes:
            if etape.get("etat") != "terminée":
                prochaine = etape
                break

        if not prochaine:
            print("✅ Toutes les étapes sont terminées. Aucune étape à activer.")
            return False

        # Mise à jour de l'état global
        projet["etat"] = {
            "etape": str(prochaine.get("id", "?")),
            "libelle": prochaine.get("titre", "Étape sans titre")
        }

        with open(fichier_projet, "w", encoding="utf-8") as f:
            json.dump(projet, f, indent=2, ensure_ascii=False)

        print(f"🟢 Étape {prochaine.get('id')} activée automatiquement : {prochaine.get('titre')}")
        return True

    except Exception as e:
        print(f"⚠️ Impossible d’activer l’étape suivante : {e}")
        return False

# ========== MAIN ==========

def main():
    args = parser_arguments()
    config = charger_config()
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proto_path = os.path.join(base_dir, config["chemin_protocole"])
    logs_dir = os.path.join(base_dir, config["chemin_logs"])
    prompt_path = os.path.join(base_dir, config["chemin_contextes"])
    if not args.projet:
        # Aucune commande explicite – détection automatique du projet actif
        projet_actif, nom_projet, chemin_projet_actif = detecter_projet_actif()
        if not projet_actif:
            print("❌ Aucun projet actif trouvé. Veuillez spécifier --projet.")
            return
    else:
        # Chargement du projet indiqué
        # Recherche récursive dans 04_PROJETS
        chemin_projet = None
        for racine, _, fichiers in os.walk("04_PROJETS"):
            for fichier in fichiers:
                if fichier == f"{args.projet}.json":
                    chemin_projet = os.path.join(racine, fichier)
                    break
            if chemin_projet:
                break

        if not chemin_projet or not os.path.exists(chemin_projet):
            print(f"❌ Projet non trouvé (même en recherche récursive) : {args.projet}")
            return

        with open(chemin_projet, "r", encoding="utf-8") as f:
            projet_actif = json.load(f)
        nom_projet = args.projet
        chemin_projet_actif = chemin_projet

    # === Chargement du protocole ===
    try:
        with open(proto_path, "r", encoding="utf-8") as proto:
            protocole = json.load(proto)
            print(f"📡 Protocole chargé : {protocole.get('version', 'Inconnu')}")
    except Exception as e:
        print(f"⚠️  Erreur lors du chargement du protocole : {e}")
        protocole = {}

    print(f"🚀 Lancement de Carson v{config['version']} - {config['nom']}")
    print(f"Description : {config['description']}")
    print("-" * 50)

    # === Chargement du projet actif ===
    projet_actif = None
    nom_projet = ""
    chemin_projet_actif = ""

    projets_dir = os.path.join(base_dir, "04_PROJETS")

    try:
        projets_valides = []
        for racine, _, fichiers in os.walk(projets_dir):
            for fichier in fichiers:
                if fichier.endswith(".json"):
                    chemin = os.path.join(racine, fichier)
                    with open(chemin, "r", encoding="utf-8") as f:
                        contenu = f.read().strip()
                        try:
                            data = json.loads(contenu)
                            if "nom" in data and "etapes" in data:
                                projets_valides.append({"chemin": chemin, "data": data})
                        except json.JSONDecodeError:
                            print(f"⚠️ JSON invalide ignoré : {chemin}")
                            continue

        actifs = [p for p in projets_valides if p["data"].get("actif")]

        if len(actifs) == 1:
            projet_actif = actifs[0]["data"]
            nom_projet = projet_actif.get("nom", "projet-inconnu")
            chemin_projet_actif = actifs[0]["chemin"]
            print(f"📁 Projet actif : {nom_projet}")
        elif len(actifs) > 1:
            print("⚠️ Plusieurs projets actifs détectés :")
            for i, p in enumerate(actifs, 1):
                print(f"{i}. {p['data'].get('nom', 'projet-inconnu')}")
            choix = input("👉 Entrez le numéro du projet à activer : ").strip()
            try:
                index = int(choix) - 1
                projet_actif = actifs[index]["data"]
                nom_projet = projet_actif.get("nom", "projet-inconnu")
                chemin_projet_actif = actifs[index]["chemin"]
                print(f"📁 Projet sélectionné : {nom_projet}")
            except:
                print("❌ Sélection invalide. Aucun projet activé.")
        else:
            print("⚠️ Aucun projet actif détecté dans 04_PROJETS.")

    except Exception as e:
        print(f"⚠️ Erreur lors du chargement des projets : {e}")
    # Affichage si projet trouvé ou non
    if projet_actif:
        id_etape, titre_etape, details = charger_etape_en_cours(projet_actif, chemin_projet_actif)

        # Mise à jour automatique du fichier session_prompt avec le numéro d'étape
        chemin_prompt = os.path.join(base_dir, "03_GPT_INTERACTION", f"session_prompt_{nom_projet}.md")
        if os.path.exists(chemin_prompt):
            try:
                with open(chemin_prompt, "r", encoding="utf-8") as f:
                    contenu = f.read()
                import re
                contenu = re.sub(r"(📌 Étape\s*:\s*)\d+", lambda m: f"{m.group(1)}{id_etape}", contenu)
                with open(chemin_prompt, "w", encoding="utf-8") as f:
                    f.write(contenu)
                print(f"🛠️ Fichier session_prompt mis à jour avec l’étape : {id_etape}")
            except Exception as e:
                print(f"❌ Erreur mise à jour étape dans session_prompt : {e}")


        if id_etape:
            print("--------------------------------------------------")
            print(f"📁 Projet actif : {nom_projet}")
            print(f"📌 Étape en cours : {id_etape} – {titre_etape}")
            print("🧩 Détails de l'étape :")
            print(f"    📋 Objectifs :")
            for objectif in details.get("objectifs", []):
                print(f"     - {objectif}")
            print(f"    🧠 Résumé : {details.get('résumé', 'Aucun résumé disponible')}")
            print("--------------------------------------------------")
        else:
            print("⚠️ Aucune étape marquée 'en cours' dans ce projet.")
    # === Vérification présence session_prompt_<projet>.md
    nom_fichier_prompt = f"session_prompt_{nom_projet.replace(' ', '_')}.md"
    chemin_prompt = os.path.join(base_dir, "03_GPT_INTERACTION", f"session_prompt_{nom_projet}.md")

    session_info = {}

    if not os.path.exists(chemin_prompt): 
        print(f"⚠️ Fichier de session manquant : {nom_fichier_prompt}")
        print("👉 ChatGPT : prépare un bloc de session complet appelé session_prompt_<projet>.md")
        print("   Pour ce faire, demande la structure session_prompt_structure.md à l'utilisateur (chemin : 03_GPT_INTERACTION).")
        session_info["session_prompt_a_creer"] = True
    else:
        print(f"📄 Fichier de session détecté : {nom_fichier_prompt}")
        session_info["session_prompt_a_creer"] = False
        session_info["chemin_prompt"] = chemin_prompt
    
    # === Création d’un log de session ===
    try:
        os.makedirs(logs_dir, exist_ok=True)
        log_file = os.path.join(logs_dir, f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        with open(log_file, "w", encoding="utf-8") as log:
            log.write(f"Session Carson démarrée à {datetime.now()}\n")
        print(f"🗂️  Log enregistré dans : {log_file}")
    except Exception as e:
        print(f"⚠️  Erreur d’écriture des logs : {e}")

    # === Génération et affichage du bloc de session GPT ===
    if not projet_actif:
        print("⚠️ Aucun projet actif détecté, génération du bloc de session ChatGPT annulée.")
    else:
        try:
            resume_path = os.path.join(base_dir, f"03_GPT_INTERACTION/session_prompt_{nom_projet}.md")
            if os.path.exists(resume_path):
               print("\n📤 Bloc de session prêt à envoyer à ChatGPT :\n")
               with open(resume_path, "r", encoding="utf-8") as f:
                    print(f.read())
            else:
                print(f"⚠️ Bloc de session non trouvé pour {nom_projet}, il sera généré après résumé.")

        except Exception as e:
            print(f"⚠️ Impossible de générer le bloc de session ChatGPT : {e}")

    # === Fin de lancement ===
    print("-" * 50)
    print(f"📅 Session démarrée à {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Lancement conditionnel :

def demander_resume_ia(projet: str):
    print(f"\n🧠 Lancement de la commande : demander_resume_ia --projet {projet}")

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # === Chemins projet et résumé ===
    resume_dir = os.path.join(base_dir, "..", "02_MEMOIRE", "resumes_ia", projet)
    resume_path = os.path.join(resume_dir, "dernier_resume.txt")
    chemin_projets = os.path.normpath(os.path.join(base_dir, "..", "04_PROJETS"))
    log_dir = os.path.join(base_dir, "..", "02_MEMOIRE", "logs_chatgpt", projet)

    os.makedirs(resume_dir, exist_ok=True)

    # === Lecture dernier résumé IA (hors bloc zoom)
    resume_ancien = ""
    resume_existant = False
    if os.path.exists(resume_path):
        with open(resume_path, "r", encoding="utf-8") as f:
            contenu = f.read().strip()
            if contenu == "":
                print("⚠️ Résumé IA existant mais vide. Une nouvelle génération va être lancée.")
            else:
                print("📄 Résumé IA précédent détecté.")
                resume_ancien = contenu.split("🔍 ZOOM SUR L’ÉTAPE EN COURS")[0].strip()
                resume_existant = True
    else:
        print("⚠️ Aucun résumé IA précédent trouvé. Génération d’un résumé complet requise.")

    # === Lecture du dernier log GPT
    if not os.path.exists(log_dir):
        print(f"❌ Dossier de logs introuvable : {log_dir}")
        return

    fichiers_logs = sorted([f for f in os.listdir(log_dir) if f.endswith(".txt")])

    if not fichiers_logs:
        print("❌ Aucun log GPT trouvé dans :", log_dir)
        print("💡 Vérifie que le fichier log_chatgpt_<YYYY-MM-DD>.txt est bien présent et correctement nommé.")
        return
    else:
        print(f"📄 Fichiers log GPT détectés ({len(fichiers_logs)} fichier(s)) : {', '.join(fichiers_logs)}")


    dernier_log_path = os.path.join(log_dir, fichiers_logs[-1])
    with open(dernier_log_path, "r", encoding="utf-8") as f:
        dernier_log = f.read().strip()

    # === Extraction projet.json
    projet_json = None
    chemin_projet = None
    for racine, _, fichiers in os.walk(chemin_projets):
        for fichier in fichiers:
            if fichier.endswith(".json"):
                chemin = os.path.join(racine, fichier)
                with open(chemin, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("nom") == projet:
                        projet_json = data
                        chemin_projet = chemin
                        break

    if not projet_json:
        print(f"❌ Projet JSON introuvable pour : {projet}")
        return

    # === Génération des blocs à inclure
    etape_en_cours = projet_json.get("etat", {}).get("etape")
    etape_libelle = projet_json.get("etat", {}).get("libelle", "")
    etape_complet = f"{etape_en_cours} – {etape_libelle}"

    # Préparer blocs de zoom uniquement si une étape est en cours
    inserer_bloc_zoom = False
    bloc_zoom = ""
    details_etape = {}
    
    if etape_en_cours and str(etape_en_cours).lower() != "null":
        etapes_detaillees = projet_json.get("etapes_detaillees", {})
        str_id = str(etape_en_cours)
        candidats = [
            str_id,
            int(str_id) if str_id.isdigit() else None,
            f"Étape {str_id}"
        ]

        for key in candidats:
            if key in etapes_detaillees:
                details_etape = etapes_detaillees[key]
                inserer_bloc_zoom = True
                break

        if inserer_bloc_zoom:
            bloc_zoom = f"🔍 ZOOM SUR L’ÉTAPE EN COURS ({etape_complet}) :\n```json\n{json.dumps(details_etape, indent=2, ensure_ascii=False)}\n```"
        else:
            print(f"⚠️ Bloc etapes_detaillees[{etape_en_cours}] introuvable. Le résumé sera généré sans bloc zoom.")

    else:
        # Aucune étape en cours – on force l'étape 0
        etape_en_cours = "0"
        etape_libelle = "Aucune étape en cours"
        etape_complet = f"{etape_en_cours} – {etape_libelle}"
        print("ℹ️ Aucune étape en cours détectée – résumé généré sans zoom sur l’étape.")

    if not details_etape:
        print(f"⚠️ Bloc etapes_detaillees[{etape_en_cours}] vide ou introuvable.")
        print(f"🔍 Clés disponibles : {list(etapes_detaillees.keys())}")
        print("❌ Annulation de la génération du résumé : impossible de récupérer les détails de l'étape.")
        return
   
    bloc_zoom = f"🔍 ZOOM SUR L’ÉTAPE EN COURS ({etape_complet}) :\n```json\n{json.dumps(details_etape, indent=2, ensure_ascii=False)}\n```"
    bloc_etapes = f"🧩 LISTE DES ÉTAPES POUR DÉDUCTION DE LA PROGRESSION :\n```json\n{json.dumps(projet_json.get('etapes', []), indent=2, ensure_ascii=False)}\n```"

    # === Création du prompt final
    # === Création du prompt final
    prompt = f"""
Tu es Carson, une IA locale intégrée dans un système de projet collaboratif.

Tu dois générer un **résumé synthétique clair en 3 parties seulement**, destiné à ChatGPT, à partir des informations suivantes.

🔹 Format attendu (dans cet ordre exact) :
1. Activités
2. Décisions
3. Avancées notables

🔹 Règles OBLIGATOIRES :
- **Maximum 400 mots au total** pour les 3 parties.
- **Ne répète jamais les étapes une par une**.
- Dans la partie 3 (Avancées notables), **déduis automatiquement l’état des étapes** à partir de la liste fournie, et résume-les en une ligne du type :  
  "Étapes 1 à 6 terminées, 7 en cours, 8 à 10 à venir."
""".strip()

    if inserer_bloc_zoom:
        prompt += f"\n\n- À la fin du résumé, ajoute **exactement** le bloc suivant, sans l’interpréter, ni le résumer :\n\n{bloc_zoom}"

    prompt += f"""

---

🔸 Matériaux d’analyse (à synthétiser librement, sans copier) :

Dernier résumé IA :
{resume_ancien}

Dernier log de session GPT :
{dernier_log}

{bloc_etapes}

⚠️ Ne reproduis jamais le bloc « Matériaux d’analyse ». Limite ta réponse au résumé synthétique uniquement.

""".strip()


    # === Appel IA locale
    resume = ask_local_ai(prompt.strip())
    if not resume:
        print("❌ Résumé IA non généré ou vide.")
        print("💡 Vérifie si la réponse d’Hermes a été reçue ou si le prompt était bien formaté.")
        return
    else:
        print("✅ Résumé IA généré avec succès.")
    try:
        with open(resume_path, "w", encoding="utf-8") as f:
            f.write(resume.strip())
        print(f"📝 Résumé IA enregistré dans : {resume_path}")
    except Exception as e:
        print(f"❌ Impossible d’enregistrer le résumé IA : {e}")
    
    if os.path.exists(resume_path) and os.path.getsize(resume_path) > 0:
        print("✅ Fichier dernier_resume.txt bien enregistré et non vide.")
    else:
        print("⚠️ Attention : fichier dernier_resume.txt vide ou absent.")

    # === Remplacement dans fichier .md
    chemin_prompt = os.path.join(base_dir, "..", "03_GPT_INTERACTION", f"session_prompt_{projet}.md")
    try:
        with open(chemin_prompt, "r", encoding="utf-8") as f:
            contenu = f.read()

        import re
        # Supprimer l'ancien bloc résumé Carson de manière sûre
        contenu = re.sub(
            r"## 🧠 Résumé Carson – Étape.*?(?=\n## |\Z)",
            "",
            contenu,
            flags=re.DOTALL
        )

        # Préparer le nouveau bloc avec titre complet
        etape_complet = f"{etape_en_cours} – {projet_json.get('etat', {}).get('libelle', '')}"
        nouveau_bloc = f"\n\n## 🧠 Résumé Carson – Étape {etape_complet}\n{resume.strip()}\n"

        # Nettoyage et ajout
        contenu = contenu.strip() + nouveau_bloc + "\n"

        # Sauvegarde
        with open(chemin_prompt, "w", encoding="utf-8") as f:
            f.write(contenu)

        print("✅ Résumé intégré au session_prompt avec succès.")

    except Exception as e:
        print(f"❌ Erreur mise à jour fichier markdown : {e}")

if __name__ == "__main__":
    args = parser_arguments()
    if args.action == "demander_resume_ia":
        demander_resume_ia(args.projet)
    else:
        main()


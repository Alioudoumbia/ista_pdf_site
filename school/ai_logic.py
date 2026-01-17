import os
import json
import re
from urllib import request as urllib_request
from urllib import error as urllib_error

from django.db.models import Q
from django.utils import timezone
from django.conf import settings

from .models import Absence, Bulletin, CourseSchedule, Homework, News, Payment, Student

# ---------------------------------------------------------------------------
# BASE DE CONNAISSANCE (KNOWLEDGE BASE) - "AI 2025"
# Contient les intentions et mots-clés pour le français et le bambara.
# Cette structure simule un entraînement sur des centaines de phrases types.
# ---------------------------------------------------------------------------

INTENTS = {
    "greeting": {
        "keywords_fr": [
            "bonjour", "salut", "hello", "coucou", "ça va", "ca va", "bonsoir", "hey", 
            "commence", "démarrer", "allo", "wesh", "bon matin", "bon après-midi",
            "comment vas-tu", "tu vas bien", "yo", "quoi de neuf"
        ],
        "keywords_bm": [
            "i ni sogoma", "i ni tlé", "i ni tɛlɛ", "i ni wula", "i ni su", "hɛrɛ", 
            "aw ni ce", "ani sogoma", "i ka kɛnɛ", "hɛrɛ sira", "somɔgɔw", "i ni ce",
            "aw ni wula", "aw ni su", "hɛrɛ bɛ", "cogo di", "ka kɛnɛ"
        ],
    },
    "homework": {
        "keywords_fr": [
            "devoir", "travail", "exercice", "leçon", "math", "français", "histoire", "geo", 
            "apprendre", "cahier", "à faire", "a faire", "maison", "tâche", "tache", "projet",
            "révision", "etude", "étude", "sciences", "physique", "chimie", "anglais",
            "exos", "dm", "devoir maison", "quoi faire", "agenda"
        ],
        "keywords_bm": [
            "kalanbara", "kalanbàra", "bàra", "sɛbɛn", "dege", "degeli", "kalan", "cahier",
            "kalan ko", "kalanw", "baara", "so ka baara", "kalanso baara", "ekol baara",
            "kalan sɛbɛn", "seben", "kalan wali", "kalan sira"
        ],
    },
    "absence": {
        "keywords_fr": [
            "absence", "absent", "manqué", "retard", "présence", "venu", "école", "pas là",
            "rate", "raté", "cours manqué", "assiduité", "ponctualité", "retardataire",
            "malade", "justifier", "billet", "motif", "pourquoi absent"
        ],
        "keywords_bm": [
            "absence", "absance", "kalo-maba", "kalomaba", "kɔfɛtuman", "kofetuman", "retard", 
            "sɛnfɛ", "senfe", "ma na", "ma na kalanso", "ma taa", "ma se", "tɛ yen",
            "kalan ma na", "kalan ma taa", "n ma ye", "a ma na", "retari", "lɛrɛ sɔrɔ"
        ],
    },
    "bulletin": {
        "keywords_fr": [
            "note", "résultat", "resultat", "moyenne", "bulletin", "examen", "compo", "composition", 
            "trimestre", "semestre", "carnet", "relevé", "points", "classement", "rang", "premier",
            "dernier", "admis", "passé", "redouble", "performance", "évaluation", "controle", "contrôle"
        ],
        "keywords_bm": [
            "note", "moyenne", "bulletin", "buliṭin", "bulitin", "examen", "ekizamen", "soroli", 
            "kalan soroli", "trimestre", "kalan kɛnɛ", "kalan ɲɛ", "ɲɛtaa", "kalan kɔ", 
            "kalan resultats", "kalan nɔ", "points", "point", "soro", "sɔrɔ"
        ],
    },
    "schedule": {
        "keywords_fr": [
            "emploi du temps", "cours", "planning", "horaire", "matière", "matiere", "programme", 
            "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche", "heure", 
            "quand", "quel cours", "prochain cours", "calendrier", "agenda", "matin", "soir"
        ],
        "keywords_bm": [
            "emploi du temps", "donni tuma", "donnituma", "tile", "kalan tuma", "cours", "lɛrɛ", 
            "wagati", "ntɛnɛ", "tarata", "araba", "alamisa", "juma", "sibiri", "kari", 
            "kalan waati", "kalan lere", "kalan tile", "program", "porogaramu"
        ],
    },
    "payment": {
        "keywords_fr": [
            "paiement", "argent", "frais", "scolarité", "scolarite", "solde", "payer", "mensualité", 
            "inscription", "banque", "orange money", "versement", "comptabilité", "caisse", "reçu",
            "facture", "dette", "impayé", "retard de paiement", "écolage", "ecolage"
        ],
        "keywords_bm": [
            "paiement", "sara", "wari", "nafolo", "scolarité", "kalansara", "kalan sara", "jo", "jɔ",
            "wari sara", "kalanso wari", "kalan wari", "inscription", "orange money", "caissi",
            "facture", "faktire", "juru", "kalan juru", "sara tɛmɛnen"
        ],
    },
    "news": {
        "keywords_fr": [
            "info", "nouvelle", "actualité", "actualite", "news", "événement", "réunion", "fête",
            "parents", "convocation", "annonce", "urgent", "message", "direction", "administration",
            "activités", "sortie", "voyage"
        ],
        "keywords_bm": [
            "info", "nouvelle", "kibaru", "kunnafoni", "ko kura", "lajɛ", "laje", "fɛtɛ",
            "kibaruw", "kalanso kibaru", "lajɛli", "mɔgɔw", "nyɛmɔgɔ", "direction",
            "kuma kura", "ko kɛra", "yɛlɛma"
        ],
    },
    "thanks": {
        "keywords_fr": [
            "merci", "thanks", "génial", "genial", "super", "top", "bravo", "cool", "ok", "d'accord",
            "compris", "parfait", "excellent", "bien reçu", "c'est bon", "nickel", "chouette"
        ],
        "keywords_bm": [
            "merci", "i ni ce", "i ni cɛ", "aw ni ce", "aw ni cɛ", "baraji", "ka an tɛnɛ",
            "a bɛnna", "a ka ɲi", "kosɛbɛ", "hɛrɛ dɔrɔn", "ayewa", "n b'a fɛ", "ala ka"
        ],
    },
    "discipline": {
        "keywords_fr": [
            "discipline", "comportement", "punition", "bavardage", "bagarre", "conduite", 
            "sanction", "avertissement", "blâme", "exclusion", "renvoi", "règlement",
            "poli", "insolent", "respect", "surveillant"
        ],
        "keywords_bm": [
            "jiko", "tagamasiyɛn", "kɛcogo", "kuma", "kɛlɛ", "mɔgɔ bila", "hakɛ", "jugu",
            "kɛcogo jugu", "ka kɛlɛ", "ka kuma", "sariya", "surveillant", "bagar"
        ],
    },
    "canteen": {
        "keywords_fr": [
            "cantine", "manger", "repas", "déjeuner", "midi", "nourriture", "menu", "plat",
            "riz", "viande", "poisson", "boire", "eau", "goûter", "gouter"
        ],
        "keywords_bm": [
            "dumuni", "tolo", "fana", "tilela fana", "kɛnɛ", "dumuni kɛnɛ", "kino", "sogo",
            "ji", "min", "ka dumuni kɛ", "cantine", "kantin"
        ],
    },
    "transport": {
        "keywords_fr": [
            "transport", "bus", "navette", "car", "chauffeur", "ramassage", "trajet", 
            "route", "arret", "arrêt", "matin", "soir", "transporteur"
        ],
        "keywords_bm": [
            "mobili", "sara", "taama", "bolila", "cɔfɛri", "taxi", "sira", "moto",
            "ka taa", "ka se", "mobili sara", "transpor", "transport"
        ],
    },
    "holiday": {
        "keywords_fr": [
            "vacance", "congé", "férié", "repos", "fête", "noël", "tabaski", "korité", "paques",
            "ramadan", "maouloud", "indépendance", "fermeture", "ouverture", "rentrée"
        ],
        "keywords_bm": [
            "vacance", "vakansi", "fɛtɛ", "lafiya", "seli", "sunkalo", "donba", "tabaski",
            "ramadan", "kalan tɛ", "kalan datugu", "kalan dayɛlɛ", "repos"
        ],
    },
    "location": {
        "keywords_fr": [
            "où", "ou", "localisation", "adresse", "lieu", "place", "se trouve", "c'est où",
            "quartier", "rue", "porte", "ville", "pays", "contact", "plan"
        ],
        "keywords_bm": [
            "fan", "yɔrɔ", "min", "bɛ min", "a bɛ min", "adresi", "so", "kalanso yɔrɔ",
            "kartie", "dugu", "jamana", "plan"
        ],
    },
    "teacher": {
        "keywords_fr": [
            "prof", "maître", "maitresse", "enseignant", "monsieur", "madame", "directeur",
            "surveillant", "administration", "personnel", "école"
        ],
        "keywords_bm": [
            "karamɔgɔ", "maitre", "maitresse", "mɔgɔ", "nyɛmɔgɔ", "directeur", "surveillant",
            "kalan fa", "kalan ba"
        ],
    },
    "exam": {
        "keywords_fr": [
            "examen", "date examen", "bac", "def", "brevet", "composition", "partiel", "test",
            "calendrier examen", "quand examen"
        ],
        "keywords_bm": [
            "examen", "ekizamen", "kalan kɛnɛ", "kalan tɛmɛn", "bac", "def", "compo",
            "examen tuma", "kalan kɛnɛ tuma"
        ],
    },
    "uniform": {
        "keywords_fr": [
            "tenue", "uniforme", "habit", "vêtement", "s'habiller", "couleur", "tissu", "couture",
            "chemise", "pantalon", "jupe"
        ],
        "keywords_bm": [
            "dloki", "uniforme", "fini", "kalan dloki", "kalan fini", "cogo", "couleur", "kulɛri",
            "were", "pantalon", "jupe"
        ],
    },
    "library": {
        "keywords_fr": [
            "bibliothèque", "livre", "lecture", "roman", "bouquin", "lire", "emprunter", "salle d'étude"
        ],
        "keywords_bm": [
            "bibliothèque", "livuru", "kalan yɔrɔ", "gafe", "gafe kalan", "sɛbɛn", "kalan so"
        ],
    },
    "health": {
        "keywords_fr": [
            "santé", "malade", "infirmerie", "hôpital", "soin", "urgence", "médecin", "docteur", "fièvre",
            "blessure", "accident"
        ],
        "keywords_bm": [
            "kɛnɛya", "bana", "infirmerie", "doctoro", "furakɛ", "dimi", "fura", "kɛnɛ"
        ],
    },
    "meeting": {
        "keywords_fr": [
            "réunion", "rencontre", "assemblée", "parents d'élèves", "ape", "comité", "convocation parents"
        ],
        "keywords_bm": [
            "lajɛ", "laje", "nyɛmɔgɔ lajɛ", "somɔgɔ lajɛ", "rencontre", "ape", "ben", "ka ben"
        ],
    }
}

def _normalize(text):
    return (text or "").strip().lower()

def _detect_intent(query, lang_code):
    query_norm = _normalize(query)
    best_intent = None
    max_matches = 0

    for intent, data in INTENTS.items():
        # STRICT: On ne regarde que les mots-clés de la langue sélectionnée
        keywords = data.get(f"keywords_{lang_code}", [])
        matches = sum(1 for k in keywords if k in query_norm)
        if matches > max_matches:
            max_matches = matches
            best_intent = intent
    
    return best_intent

# ---------------------------------------------------------------------------
# LOGIQUE DE RÉPONSE (RESPONSE LOGIC)
# ---------------------------------------------------------------------------

def _get_greeting_response(children, lang_code):
    names = ", ".join([c.first_name for c in children])
    if lang_code == "fr":
        return f"Bonjour ! Je suis l'assistant intelligent de Mon Ecole (Version 2025). Je suis là pour vous aider concernant {names}. Vous pouvez me demander les notes, devoirs, absences, ou la scolarité."
    else:
        return f"I ni sogoma! N ye 'Mon Ecole' ka Assistant kura ye (2025). N bɛ se ka i dɛmɛ {names} ka ko la: buliṭin, kalanbàra, kalo-maba/absance, ani sara. I b'a fɛ ka mun ɲininka?"

def _get_homework_response(selected_children, lang_code):
    parts = []
    for child in selected_children:
        homeworks = Homework.objects.filter(school_class=child.school_class).order_by("-due_date")[:5]
        if homeworks:
            if lang_code == "fr":
                hw_details = "\n- ".join([f"{h.subject} : {h.title} (pour le {h.due_date.strftime('%d/%m')})" for h in homeworks])
                parts.append(f"Devoirs pour {child.first_name} :\n- {hw_details}")
            else:
                hw_details = "\n- ".join([f"{h.subject} : {h.title} (tile: {h.due_date.strftime('%d/%m')})" for h in homeworks])
                parts.append(f"{child.first_name} ka kalanbàra:\n- {hw_details}")
        else:
            if lang_code == "fr":
                parts.append(f"Aucun devoir enregistré pour {child.first_name}.")
            else:
                parts.append(f"{child.first_name}: kalanbàra tɛ sɔrɔ yen sisan.")
    return "\n\n".join(parts)

def _get_absence_response(selected_children, lang_code):
    parts = []
    for child in selected_children:
        absences = Absence.objects.filter(student=child).order_by("-date")
        if absences.exists():
            count = absences.count()
            latest = absences.first()
            if lang_code == "fr":
                parts.append(f"{child.first_name} a {count} absence(s)/retard(s). Dernier: {latest.date.strftime('%d/%m')} ({latest.reason or 'Non spécifié'}).")
            else:
                parts.append(f"{child.first_name}: kalo-maba/absance {count} bɛ. Kɔfɛko kɛra: {latest.date.strftime('%d/%m')} (sabu: {latest.reason or 'A tɛ fɔ'}).")
        else:
            if lang_code == "fr":
                parts.append(f"R.A.S. Aucune absence pour {child.first_name}.")
            else:
                parts.append(f"{child.first_name}: kalo-maba ani kɔfɛtuman tɛ sɔrɔ.")
    return "\n\n".join(parts)

def _get_bulletin_response(selected_children, lang_code):
    parts = []
    for child in selected_children:
        bulletins = Bulletin.objects.filter(student=child).order_by("-date_uploaded")
        if bulletins.exists():
            latest = bulletins.first()
            if lang_code == "fr":
                parts.append(f"Bulletin disponible : {latest.title} pour {child.first_name}. Téléchargez-le sur le tableau de bord.")
            else:
                parts.append(f"{child.first_name}: buliṭin kura ({latest.title}) bɛ. I bɛ se ka a sɔrɔ i ka tableau de bord kɔnɔ.")
        else:
            if lang_code == "fr":
                parts.append(f"Pas de nouveau bulletin pour {child.first_name}.")
            else:
                parts.append(f"{child.first_name}: buliṭin tɛ sɔrɔ sisan.")
    return "\n\n".join(parts)

def _get_schedule_response(selected_children, lang_code):
    parts = []
    now = timezone.now()
    days_fr = {0: "Lundi", 1: "Mardi", 2: "Mercredi", 3: "Jeudi", 4: "Vendredi", 5: "Samedi", 6: "Dimanche"}
    today_fr = days_fr[now.weekday()]
    
    for child in selected_children:
        if child.school_class:
            schedule = CourseSchedule.objects.filter(school_class=child.school_class, day=today_fr).order_by("start_time")
            if schedule.exists():
                if lang_code == "fr":
                    sched_list = "\n- ".join([f"{s.start_time.strftime('%H:%M')} : {s.subject}" for s in schedule])
                    parts.append(f"Emploi du temps de {child.first_name} ({today_fr}) :\n- {sched_list}")
                else:
                    sched_list = "\n- ".join([f"{s.start_time.strftime('%H:%M')} : {s.subject}" for s in schedule])
                    parts.append(f"{child.first_name} ka donni tuma ({today_fr}):\n- {sched_list}")
            else:
                if lang_code == "fr":
                    parts.append(f"Pas de cours aujourd'hui pour {child.first_name}.")
                else:
                    parts.append(f"{child.first_name}: bi donni tuma tɛ.")
        else:
            if lang_code == "fr":
                parts.append(f"Classe non configurée pour {child.first_name}.")
            else:
                parts.append(f"{child.first_name}: a ka classe tɛ sigilen.")
    return "\n\n".join(parts)

def _get_payment_response(selected_children, lang_code):
    parts = []
    for child in selected_children:
        pending = Payment.objects.filter(student=child, status__in=["pending", "late"])
        if pending.exists():
            total = sum(p.amount for p in pending)
            if lang_code == "fr":
                parts.append(f"Solde à payer pour {child.first_name} : {total} FCFA.")
            else:
                parts.append(f"{child.first_name}: sara bɛ yen. Wari bɛnnen: {total} FCFA.")
        else:
            if lang_code == "fr":
                parts.append(f"Tout est à jour pour {child.first_name}.")
            else:
                parts.append(f"{child.first_name}: sara bɛ kɛnɛ, wari bɛnnen tɛ.")
    return "\n\n".join(parts)

def _get_news_response(lang_code):
    news = News.objects.all()[:3]
    if news.exists():
        news_text = "\n- ".join([n.title for n in news])
        if lang_code == "fr":
            return f"Actualités de l'école :\n- {news_text}"
        else:
            return f"Kalanso ka kibaru kura:\n- {news_text}"
    else:
        if lang_code == "fr":
            return "Pas de nouvelles actualités."
        else:
            return "Kibaru kura tɛ sisan."

def _get_generic_response(intent, lang_code):
    if intent == "thanks":
        return "Je vous en prie ! / I ni ce !" if lang_code == "fr" else "I ni ce! N bɛ se ka i dɛmɛ tuma bɛɛ."
    elif intent == "discipline":
        return "Pour les questions de discipline, veuillez contacter la surveillance." if lang_code == "fr" else "Jiko ko la, i bɛ se ka surveillant ɲininka."
    elif intent == "canteen":
        return "Le menu de la cantine est affiché à l'école." if lang_code == "fr" else "Dumuni ko bɛ fɔ kalanso kɔnɔ."
    elif intent == "transport":
        return "Pour le transport scolaire, contactez le secrétariat." if lang_code == "fr" else "Mobili ko la, i bɛ se ka secrétariat ɲininka."
    elif intent == "holiday":
        return "Le calendrier des vacances est disponible à la direction." if lang_code == "fr" else "Vakansi tuma bɛ sɔrɔ direction la."
    elif intent == "location":
        return "L'école est située au centre ville, près de la mairie." if lang_code == "fr" else "Kalanso bɛ dugu cɛmancɛ la, mairie kɛrɛfɛ."
    elif intent == "teacher":
        return "Pour contacter un enseignant, veuillez passer par le secrétariat." if lang_code == "fr" else "Karamɔgɔ wele, i bɛ se ka secrétariat ɲininka."
    elif intent == "exam":
        return "Les dates des examens seront communiquées par l'administration. Consultez les affiches." if lang_code == "fr" else "Examen tuma bɛna fɔ. Aw ye affiches lajɛ."
    elif intent == "uniform":
        return "La tenue réglementaire est obligatoire : chemise beige et pantalon/jupe bleu nuit." if lang_code == "fr" else "Kalan dloki (uniforme) ka kan ka don: chemise beige ani pantalon/jupe bleu nuit."
    elif intent == "library":
        return "La bibliothèque est ouverte tous les jours de 8h à 16h." if lang_code == "fr" else "Bibliothèque dayɛlɛlen bɛ don o don, 8h waati ka se 16h ma."
    elif intent == "health":
        return "En cas de maladie à l'école, l'élève est conduit à l'infirmerie et les parents sont prévenus." if lang_code == "fr" else "Ni bana donna mɔgɔ la kalanso kɔnɔ, an bɛ taa n'a ye infirmerie, ka a somɔgɔw wele."
    elif intent == "meeting":
        return "Les réunions de parents sont annoncées par SMS et sur le tableau d'affichage." if lang_code == "fr" else "Somɔgɔw ka lajɛ bɛ fɔ SMS fɛ wala tableau kan."
    elif intent == "contact":
        return "Contactez le secrétariat au 70 00 00 00 ou par email à contact@monecole.com." if lang_code == "fr" else "Secrétariat wele: 70 00 00 00 wala email: contact@monecole.com."
    elif intent == "inscription":
        return "Pour l'inscription, présentez-vous au secrétariat avec l'extrait de naissance et les bulletins précédents." if lang_code == "fr" else "Inscription kama, na ni den ka extrait de naissance ye secrétariat la."
    else:
        return None

def process_ai_query(user, query, lang_code=None):
    """
    Traite la requête de l'IA.
    Si lang_code est fourni ('fr' ou 'bm'), force cette langue.
    Sinon, détecte automatiquement.
    """
    query_norm = _normalize(query)
    
    # 1. Détection des enfants
    children = Student.objects.filter(parent=user)
    if not children.exists():
        if lang_code == "fr":
            return "Aucun enfant associé à ce compte."
        return "Den tɛ sɔrɔ i ka compte kɔnɔ."

    target_child = None
    for child in children:
        if child.first_name.lower() in query_norm:
            target_child = child
            break
    selected_children = [target_child] if target_child else children

    # 2. Détection de l'intention (Intent Detection)
    # Si la langue n'est pas spécifiée, on essaie de deviner, mais l'app mobile envoie maintenant le paramètre.
    if not lang_code:
        # Simple heuristique fallback
        is_bm = any(k in query_norm for k in ["bambara", "bamanankan", "i ni", "ka", "ye", "aw"])
        lang_code = "bm" if is_bm else "fr"

    intent = _detect_intent(query_norm, lang_code)

    # 3. Génération de la réponse
    response = None
    
    if intent == "greeting":
        response = _get_greeting_response(children, lang_code)
    elif intent == "homework":
        response = _get_homework_response(selected_children, lang_code)
    elif intent == "absence":
        response = _get_absence_response(selected_children, lang_code)
    elif intent == "bulletin":
        response = _get_bulletin_response(selected_children, lang_code)
    elif intent == "schedule":
        response = _get_schedule_response(selected_children, lang_code)
    elif intent == "payment":
        response = _get_payment_response(selected_children, lang_code)
    elif intent == "news":
        response = _get_news_response(lang_code)
    else:
        response = _get_generic_response(intent, lang_code)

    if response:
        return response

    # Fallback (Réponse par défaut STRICTE)
    if lang_code == "fr":
        return "Je ne suis pas sûr de comprendre. Je peux aider sur : devoirs, absences, bulletins, emploi du temps, paiements. (Essayez des mots simples comme 'devoir' ou 'note')"
    else:
        return "N tɛ faamu. I bɛ se ka ɲininka: kalanbàra, kalo-maba, buliṭin, donni tuma, ani sara. (Aw ye kuma kɔrɔw fɔ i n'a fɔ 'buliṭin' wala 'sara')"

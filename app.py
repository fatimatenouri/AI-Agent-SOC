"""
Interface Streamlit : surveillance des alertes ELK et génération automatique
de playbooks de réponse via LLM, en direct.
"""

import sys
from datetime import datetime
from pathlib import Path

import streamlit as st
from streamlit_autorefresh import st_autorefresh

sys.path.insert(0, str(Path(__file__).parent / "src"))

from alert_collector import collecter_alertes
from config import get_es_client, get_groq_client
from historique_store import charger_incidents, sauvegarder_incidents
from playbook_generator import PROMPT_SYSTEME, construire_prompt, generer_playbook

TAILLE_LOT = 200
FENETRE_HEURES = 24  # aligné sur la fenêtre par défaut du dashboard Kibana
INTERVALLE_RAFRAICHISSEMENT_MS = 7000

ICONES_SEVERITE = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}


@st.cache_resource
def _client_es():
    return get_es_client()


@st.cache_resource
def _client_groq():
    return get_groq_client()


def _calculer_signature(alerte: dict) -> str:
    """Signature d'incident : deux alertes avec la même signature sont considérées
    comme le même incident (pas de nouveau playbook généré)."""
    champs = [
        alerte.get("rule_name"),
        alerte.get("host"),
        alerte.get("source_ip"),
        alerte.get("user"),
        alerte.get("process_command"),
    ]
    return "||".join("∅" if v is None else str(v) for v in champs)


def _icone_severite(alerte: dict) -> str:
    return ICONES_SEVERITE.get((alerte.get("severity") or "").lower(), "⚪")


def _initialiser_etat() -> None:
    if "incidents" not in st.session_state:
        st.session_state.incidents = charger_incidents()
    if "ids_connus" not in st.session_state:
        ids = set()
        for incident in st.session_state.incidents.values():
            ids.update(incident["occurrences"])
        st.session_state.ids_connus = ids
    if "baseline_faite" not in st.session_state:
        st.session_state.baseline_faite = False


def _ids_avec_playbook() -> set:
    ids = set()
    for incident in st.session_state.incidents.values():
        ids.update(incident["occurrences"])
    return ids


def _ajouter_ou_incrementer_incident(alerte: dict, client_groq) -> None:
    """Génère (si besoin) et enregistre le playbook d'une alerte, avec dédup par signature."""
    signature = _calculer_signature(alerte)

    if signature in st.session_state.incidents:
        st.session_state.incidents[signature]["occurrences"].append(alerte["id"])
    else:
        with st.spinner(f"Génération du playbook pour '{alerte['rule_name']}'..."):
            try:
                playbook = generer_playbook(client_groq, alerte)
            except Exception as erreur:
                playbook = f"⚠️ Échec de la génération du playbook : {erreur}"

        st.session_state.incidents[signature] = {
            "alerte": alerte,
            "playbook": playbook,
            "occurrences": [alerte["id"]],
        }

    st.session_state.ids_connus.add(alerte["id"])
    sauvegarder_incidents(st.session_state.incidents)


def _traiter_nouvelles_alertes(client_es, client_groq) -> list:
    """
    Détecte les alertes jamais vues et génère automatiquement leur playbook.

    Au tout premier passage (aucun historique connu), les alertes existantes
    sont marquées comme connues sans génération automatique — elles apparaissent
    dans l'onglet "Alertes non traitées" avec un bouton de génération manuelle.

    Retourne la liste complète des alertes actuellement présentes dans l'index.
    """
    alertes = collecter_alertes(client_es, taille=TAILLE_LOT, depuis_heures=FENETRE_HEURES)
    alertes_triees = sorted(alertes, key=lambda a: a.get("timestamp") or "")

    if not st.session_state.baseline_faite:
        for alerte in alertes_triees:
            st.session_state.ids_connus.add(alerte["id"])
        st.session_state.baseline_faite = True
        return alertes_triees

    for alerte in alertes_triees:
        if alerte["id"] in st.session_state.ids_connus:
            continue
        _ajouter_ou_incrementer_incident(alerte, client_groq)

    return alertes_triees


def _afficher_incident(incident: dict) -> None:
    alerte = incident["alerte"]
    nb_occurrences = len(incident["occurrences"])
    suffixe = "s" if nb_occurrences > 1 else ""

    titre = (
        f"{_icone_severite(alerte)} {alerte.get('rule_name')} — {alerte.get('host') or 'hôte inconnu'} "
        f"(🔁 {nb_occurrences} occurrence{suffixe})"
    )

    with st.expander(titre, expanded=False):
        st.caption(f"Sévérité : {alerte.get('severity')} · Score de risque : {alerte.get('risk_score')}")
        st.caption(f"Dernière détection : {alerte.get('timestamp')}")
        st.markdown(incident["playbook"])


def _afficher_alerte_non_traitee(alerte: dict, client_groq) -> None:
    col1, col2 = st.columns([4, 1])
    with col1:
        st.write(
            f"{_icone_severite(alerte)} **{alerte.get('rule_name')}** — {alerte.get('host') or 'hôte inconnu'} "
            f"· {alerte.get('timestamp')}"
        )
    with col2:
        if st.button("Générer le playbook", key=f"generer_{alerte['id']}"):
            _ajouter_ou_incrementer_incident(alerte, client_groq)
            st.rerun()


def _afficher_demo_pipeline() -> None:
    """Montre, sur un incident réel déjà traité, les 3 étapes du pipeline :
    alerte collectée -> prompt envoyé au LLM -> playbook obtenu."""
    if not st.session_state.incidents:
        st.info("Aucun incident traité pour l'instant — génère au moins un playbook pour voir la démo.")
        return

    incidents_tries = sorted(
        st.session_state.incidents.items(),
        key=lambda item: item[1]["alerte"].get("timestamp") or "",
        reverse=True,
    )
    libelles = {}
    for signature, incident in incidents_tries:
        alerte = incident["alerte"]
        libelle = f"{alerte.get('rule_name')} — {alerte.get('host') or 'hôte inconnu'} ({alerte.get('timestamp')})"
        libelles[libelle] = signature

    libelle_choisi = st.selectbox("Choisir un exemple réel :", list(libelles.keys()))
    incident = st.session_state.incidents[libelles[libelle_choisi]]
    alerte = incident["alerte"]

    st.subheader("1️⃣ Alerte collectée depuis Elasticsearch")
    st.caption("Champs extraits automatiquement par l'agent à partir de l'alerte brute (rule_name, host, IP, utilisateur, commande...).")
    st.json(alerte)

    st.subheader("2️⃣ Prompt envoyé au LLM")
    st.caption("Le LLM reçoit en réalité deux messages : les consignes de structure (toujours identiques) et le contexte de l'alerte (spécifique à chaque incident).")

    st.markdown("**Message système** — consignes de rédaction et structure imposée (identiques pour chaque alerte) :")
    st.code(PROMPT_SYSTEME, language="text")

    st.markdown("**Message utilisateur** — contexte de l'alerte (construit automatiquement à partir des champs ci-dessus) :")
    st.code(construire_prompt(alerte), language="text")

    st.subheader("3️⃣ Playbook obtenu")
    st.caption("Réponse générée par le LLM (Groq, llama-3.3-70b-versatile), affichée telle quelle.")
    st.markdown(incident["playbook"])


def main() -> None:
    st.set_page_config(page_title="Agent IA SOC", page_icon="🛡️", layout="wide")
    st.title("🛡️ Agent IA SOC")

    _initialiser_etat()
    st_autorefresh(interval=INTERVALLE_RAFRAICHISSEMENT_MS, key="rafraichissement_auto")

    try:
        client_es = _client_es()
        client_groq = _client_groq()
    except Exception as erreur:
        st.error(f"Connexion impossible : {erreur}")
        return

    try:
        toutes_les_alertes = _traiter_nouvelles_alertes(client_es, client_groq)
    except Exception as erreur:
        st.error(f"Erreur lors de la vérification des alertes : {erreur}")
        toutes_les_alertes = []

    col1, col2 = st.columns([3, 1])
    with col1:
        st.success(f"🟢 Surveillance active — dernière vérification : {datetime.now().strftime('%H:%M:%S')}")
    with col2:
        st.metric("Incidents traités", len(st.session_state.incidents))

    st.divider()

    ids_traites = _ids_avec_playbook()
    alertes_non_traitees = [a for a in toutes_les_alertes if a["id"] not in ids_traites]

    onglet_traites, onglet_non_traites, onglet_demo = st.tabs(
        [
            f"🧾 Incidents traités ({len(st.session_state.incidents)})",
            f"🕓 Alertes non traitées ({len(alertes_non_traitees)})",
            "🔍 Comment ça marche",
        ]
    )

    with onglet_traites:
        if not st.session_state.incidents:
            st.info("Aucun incident traité pour l'instant.")
        else:
            incidents_tries = sorted(
                st.session_state.incidents.values(),
                key=lambda incident: incident["alerte"].get("timestamp") or "",
                reverse=True,
            )
            for incident in incidents_tries:
                _afficher_incident(incident)

    with onglet_non_traites:
        if not alertes_non_traitees:
            st.info("Aucune alerte en attente.")
        else:
            alertes_triees_desc = sorted(
                alertes_non_traitees, key=lambda a: a.get("timestamp") or "", reverse=True
            )
            for alerte in alertes_triees_desc:
                _afficher_alerte_non_traitee(alerte, client_groq)

    with onglet_demo:
        _afficher_demo_pipeline()


if __name__ == "__main__":
    main()

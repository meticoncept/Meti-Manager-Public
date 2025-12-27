import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime  # <--- Ajouté pour gérer les dates

# --- PARTIE 1 : VOTRE SCRAPER ACTUEL (V5) ---

def get_publications_data(numero_entreprise):
    """
    SCRAPING V5 (Mode RAW URL)
    On construit l'URL manuellement pour éviter que Python n'encode mal
    les caractères spéciaux (%) qui font planter le vieux serveur du Moniteur (Erreur 500).
    """
    if not numero_entreprise:
        return []

    # 1. Formatage Strict (0401.753.808)
    clean = numero_entreprise.replace('.', '').replace(' ', '').replace('BE', '').strip()
    if len(clean) == 10:
        formatted_num = f"{clean[:4]}.{clean[4:7]}.{clean[7:]}"
    else:
        print(f"🔴 DEBUG: Numéro invalide -> {clean}")
        return []

    # 2. Construction MANUELLE de l'URL
    base_url = "http://www.ejustice.just.fgov.be/cgi_tsv/tsv_l_1.pl"
    query_string = f"?lang=fr&sql=num_ac+like+'{formatted_num}%25'"
    
    full_url = base_url + query_string
    
    print(f"🔵 DEBUG: URL Brute = {full_url}")

    # 3. Headers
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Connection': 'keep-alive'
    }

    try:
        response = requests.get(full_url, headers=headers, timeout=15)
        response.encoding = 'iso-8859-1'
        
        print(f"🟡 DEBUG: Statut = {response.status_code}")
        
        if response.status_code == 500:
             print("🔴 DEBUG: Erreur 500. Le serveur n'a pas aimé la syntaxe SQL.")
             return []
        
        if response.status_code != 200:
            print(f"🔴 DEBUG: Echec (Code {response.status_code})")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')
        page_text = soup.get_text()
        
        if "Geen resultaten" in page_text or "Pas de résultat" in page_text:
             print("🔸 DEBUG: Pas de résultat trouvé pour ce numéro.")
             return []

        results = []
        lines = page_text.split('\n')
        current_pub = {}
        count = 0
        
        for line in lines:
            line = line.strip()
            if not line: continue
                
            date_match = re.search(r'(\d{4}-\d{2}-\d{2}) /', line)
            
            if date_match:
                current_pub['date'] = date_match.group(1)
                if 'titre' not in current_pub:
                     current_pub['titre'] = "Acte Publié (Détails sur site)"
                results.append(current_pub)
                current_pub = {}
                count += 1
            elif len(line) > 5 and line.isupper() and not any(x in line for x in ['MONITEUR', 'RECHERCHE', 'LISTE', 'PAGE', 'IMAGE', 'DETAIL', 'BELGE']):
                if 'titre' not in current_pub:
                     current_pub['titre'] = line

        print(f"🟢 DEBUG: {count} actes trouvés !")
        return results[:5]

    except Exception as e:
        print(f"🔴 DEBUG CRASH: {e}")
        return []

def scan_publications(client):
    """Fonction utilitaire"""
    pubs = get_publications_data(client.numero_entreprise)
    if pubs:
        return True, pubs
    return False, []


# --- PARTIE 2 : NOUVELLE FONCTION D'IMPORTATION (MANQUANTE) ---

def process_import_text(client, raw_text):
    """
    Analyse le texte collé (Companyweb ou BCE) et met à jour le client.
    """
    if not raw_text:
        return

    # A. LOGIQUE COMPANYWEB (Financier)
    if "Baromètre de santé" in raw_text:
        # Score
        score = re.search(r'Baromètre de santé\s*([+-]?\d+[,\.]\d+)', raw_text)
        if score: 
            client.health_score = score.group(1)
            
        # Limite de crédit
        limit = re.search(r'Limite de crédit\s*([\d\s]+€?)', raw_text)
        if limit: 
            client.credit_limit = limit.group(1).strip()
            
        # Alertes
        warnings = []
        if "Rendement négatif" in raw_text: warnings.append("Rendement négatif")
        if "Liquidité" in raw_text: warnings.append("Problème Liquidité")
        if warnings:
            # Note: Assurez-vous que le champ s'appelle 'financial_warnings' ou 'companyweb_warnings' dans votre modèle
            # J'utilise 'financial_warnings' comme convenu précédemment
            if hasattr(client, 'financial_warnings'):
                client.financial_warnings = ", ".join(warnings)
            elif hasattr(client, 'companyweb_warnings'):
                client.companyweb_warnings = ", ".join(warnings)

    # B. LOGIQUE BCE (Signalétique - Extrait Intégral)
    # On cherche des mots clés typiques
    if "Données de l'entité" in raw_text or "Banque-Carrefour" in raw_text or "Forme juridique" in raw_text:
        
        # Forme juridique
        forme = re.search(r'Forme juridique\s*:\s*(.*)', raw_text)
        if forme: 
            client.forme_juridique = forme.group(1).strip()[:10] # On coupe pour correspondre aux choix (ex: SRL)
        
        # Statut (Actif/Arrêté)
        statut = re.search(r'Statut\s*:\s*(.*)', raw_text)
        if statut: 
            client.statut_bce = statut.group(1).strip()
        
        # Date de constitution (Format BCE: 01-01-2020)
        date_c = re.search(r'Date de début\s*:\s*(\d{2}-\d{2}-\d{4})', raw_text)
        if date_c: 
            try:
                dt = datetime.strptime(date_c.group(1), '%d-%m-%Y').date()
                client.date_constitution = dt
            except ValueError:
                pass

    client.save()
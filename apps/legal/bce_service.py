import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime

def fetch_bce_data(vat_number):
    """
    Scraping AVANCÉ de la BCE (KBO Public Search).
    Récupère: Nom, Adresse, Statut, Forme Juridique, Date début, NACE.
    """
    # Nettoyage
    clean_number = vat_number.upper().replace('BE', '').replace('.', '').replace(' ', '').strip()
    
    if len(clean_number) < 9:
        return {'error': "Numéro trop court"}

    url = f"https://kbopub.economie.fgov.be/kbopub/toononderneming?ondernemingsnummer={clean_number}"
    headers = {'User-Agent': 'Mozilla/5.0 (Compatible; MetiManager/2.0)'}

    try:
        response = requests.get(url, headers=headers, timeout=8)
        if "Aucune donnée trouvée" in response.text:
            return {'error': "Numéro introuvable à la BCE"}

        soup = BeautifulSoup(response.content, 'html.parser')
        
        data = {
            'success': True,
            'vat_number': f"BE{clean_number}",
            'denomination': "",
            'rue': "",
            'code_postal': "",
            'ville': "",
            'type': "PM",
            # Nouveaux champs
            'statut': "",
            'forme_legale': "",
            'date_debut': "",
            'nace': ""
        }

        # 1. Extraction via les cellules du tableau (Méthode robuste)
        tds = soup.find_all('td')
        for i, td in enumerate(tds):
            text = td.get_text(strip=True)
            
            # --- DÉNOMINATION ---
            if "Dénomination" in text and not data['denomination']:
                if i+1 < len(tds): data['denomination'] = tds[i+1].get_text(strip=True)

            # --- ADRESSE ---
            if "Adresse du siège" in text and not data['rue']:
                if i+1 < len(tds):
                    full = tds[i+1].get_text(strip=True).replace('\xa0', ' ') # Nettoyage espaces insécables
                    parts = full.split(',')
                    if len(parts) >= 2:
                        # Format: Rue X, 1000 Ville
                        city_part = parts[-1].strip()
                        data['rue'] = parts[0].strip()
                        
                        match = re.search(r'(\d{4})\s+(.+)', city_part)
                        if match:
                            data['code_postal'] = match.group(1)
                            data['ville'] = match.group(2)

            # --- STATUT (Actif/Arrêté) ---
            if "Statut" in text and not data['statut']:
                if i+1 < len(tds): 
                    data['statut'] = tds[i+1].get_text(strip=True)

            # --- FORME JURIDIQUE ---
            if "Forme légale" in text and not data['forme_legale']:
                if i+1 < len(tds):
                    data['forme_legale'] = tds[i+1].get_text(strip=True)

            # --- DATE DE DÉBUT ---
            if "Date de début" in text and not data['date_debut']:
                if i+1 < len(tds):
                    raw_date = tds[i+1].get_text(strip=True) # Ex: 25 janvier 2020
                    # Conversion simple pour le JS (YYYY-MM-DD)
                    try:
                        # Mapping des mois FR
                        months = {'janvier': '01', 'février': '02', 'mars': '03', 'avril': '04', 'mai': '05', 'juin': '06',
                                  'juillet': '07', 'août': '08', 'septembre': '09', 'octobre': '10', 'novembre': '11', 'décembre': '12'}
                        day, month_str, year = raw_date.split(' ')
                        month = months.get(month_str.lower(), '01')
                        data['date_debut'] = f"{year}-{month}-{day.zfill(2)}"
                    except:
                        data['date_debut'] = raw_date # On laisse brut si échec

        # --- NACE (Activités) ---
        # Les codes NACE sont souvent dans un autre tableau plus bas "Activités TVA"
        # On cherche tous les liens ou textes qui ressemblent à des codes NACE (format 2008)
        nace_list = []
        rows = soup.find_all('tr')
        for row in rows:
            cells = row.find_all('td')
            if len(cells) >= 2 and "Nace" in row.get_text():
                # On est dans une section d'activités
                pass
            
            # Recherche de motifs NACE (ex: 62010) dans les cellules
            for cell in cells:
                txt = cell.get_text(strip=True)
                if re.match(r'^\d{4,5}$', txt): # Code 4 ou 5 chiffres
                    # La description est souvent dans la cellule suivante
                    desc = cell.find_next_sibling('td')
                    if desc:
                        nace_list.append(f"{txt} - {desc.get_text(strip=True)}")

        if nace_list:
            data['nace'] = "\n".join(nace_list[:5]) # On garde les 5 premiers

        # Fallback PP (Si pas de dénomination, on cherche "Nom")
        if not data['denomination']:
            for i, td in enumerate(tds):
                if "Nom" in td.get_text(strip=True) and i+1 < len(tds):
                    data['denomination'] = tds[i+1].get_text(strip=True)
                    data['type'] = "PP"

        return data

    except Exception as e:
        return {'error': f"Erreur scraping: {str(e)}"}
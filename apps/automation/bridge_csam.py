import os
import re
from pypdf import PdfReader
from django.conf import settings
from apps.entities.models.person_moral import PersonneMorale
from apps.entities.models.person_phys import PersonnePhysique
from apps.entities.models.documents import Document

def extract_numbers_from_pdf(file_path):
    """
    IA de lecture : Vision Élargie.
    Détecte TVA et RN (avec ou sans formatage).
    """
    found_numbers = set()
    try:
        reader = PdfReader(file_path)
        for page in reader.pages[:3]: 
            text = page.extract_text()
            if text:
                # 1. RECHERCHE TVA / ENTREPRISE (10 chiffres)
                raw_matches_tva = re.findall(r'\b(?:BE)?\s?[01]?\d{3}[-.\s]?\d{3}[-.\s]?\d{3}\b', text)
                for m in raw_matches_tva:
                    clean = re.sub(r'\D', '', m)
                    if len(clean) == 10:
                        found_numbers.add(clean)

                # 2. RECHERCHE REGISTRE NATIONAL (11 chiffres)
                raw_matches_rn = re.findall(r'\b\d{2}[-.\s]?\d{2}[-.\s]?\d{2}[-.\s]?\d{3}[-.\s]?\d{2}\b', text)
                for m in raw_matches_rn:
                    clean = re.sub(r'\D', '', m)
                    if len(clean) == 11:
                        found_numbers.add(clean)
                    
    except Exception as e:
        print(f"Erreur lecture PDF {file_path}: {e}")
    
    return list(found_numbers)

def processing_csam_imports():
    """
    Scanne, Identifie (sans planter), et Classe.
    """
    import_dir = os.path.join(settings.MEDIA_ROOT, 'temporary', 'csam_imports')
    
    if not os.path.exists(import_dir):
        os.makedirs(import_dir)
        return "Dossier initialisé."

    files = [f for f in os.listdir(import_dir) if f.lower().endswith('.pdf')]
    success_count = 0
    details = []

    for file_name in files:
        file_path = os.path.join(import_dir, file_name)
        
        # 1. Analyse IA
        detected_numbers = extract_numbers_from_pdf(file_path)
        
        client = None
        is_pm = False
        
        # 2. Identification
        for num in detected_numbers:
            # Recherche Société (Correction: numero_entreprise)
            pm = PersonneMorale.objects.filter(numero_entreprise__icontains=num).first()
            if pm:
                client = pm
                is_pm = True
                break
            
            # Recherche Indépendant (CORRECTION ICI : registre_national)
            pp = PersonnePhysique.objects.filter(registre_national__icontains=num).first()
            if pp:
                client = pp
                is_pm = False
                break

        # 3. Action ou Rapport
        if client:
            try:
                doc_title = file_name.replace('.pdf', '').replace('_', ' ')
                new_doc = Document(
                    nom=f"Import - {doc_title}",
                    categorie='ADMIN',
                    societe=client if is_pm else None,
                    personne=None if is_pm else client,
                )
                with open(file_path, 'rb') as f:
                    new_doc.fichier.save(file_name, f)
                new_doc.save()
                
                os.remove(file_path)
                success_count += 1
                details.append(f"✅ {file_name} -> Classé pour {client}")
                
            except Exception as e:
                details.append(f"❌ Erreur technique sur {file_name}")
        
        else:
            # Message PROPRE pour l'utilisateur (pas de crash)
            if detected_numbers:
                nums_str = ", ".join(detected_numbers)
                details.append(f"⚠️ {file_name} : Numéros trouvés ({nums_str}) mais dossier client inexistant.")
            else:
                details.append(f"❓ {file_name} : Aucun numéro lisible détecté.")

    # Résumé final
    if not files:
        return "Aucun fichier à traiter."
    
    summary = f"{success_count} fichiers classés."
    # On ajoute les détails s'il y a des échecs, pour que vous compreniez pourquoi
    unclassified = [d for d in details if "✅" not in d]
    if unclassified:
        summary += " Info: " + " | ".join(unclassified[:3])
    
    return summary
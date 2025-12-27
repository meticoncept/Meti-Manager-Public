import requests
import datetime
import base64
import hashlib
import os
import uuid
from bs4 import BeautifulSoup
# Nous avons supprimé les "warnings" et "InsecureRequestWarning" car nous allons réactiver le SSL

def fetch_bce_data(vat_number):
    """
    Version V60 (Secured) : Code de référence pour demande de support BCE.
    Génère une requête strictement conforme au Cookbook R018.
    Sécurité SSL activée.
    """
    
    # --- CONFIGURATION SÉCURISÉE ---
    # On cherche les infos dans l'environnement, sinon on utilise les valeurs de test par défaut
    API_USER = os.environ.get("BCE_API_USER", "").strip()
    API_PASSWORD = os.environ.get("BCE_API_PASSWORD", "").strip()

    if not API_USER or not API_PASSWORD:
        raise RuntimeError("Missing BCE credentials: set BCE_API_USER and BCE_API_PASSWORD in env")
    URL = "https://kbopub-acc.economie.fgov.be/kbopubws180000/services/wsKBOPub"

    # Nettoyage TVA
    clean_num = vat_number.replace('BE', '').replace('.', '').replace(' ', '').strip()
    if len(clean_num) == 9: clean_num = "0" + clean_num

    # --- CRYPTOGRAPHIE WS-SECURITY ---
    now = datetime.datetime.utcnow()
    expires = now + datetime.timedelta(minutes=5)
    
    # Format Zoulou (ISO 8601 strict)
    created_str = now.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    expires_str = expires.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    # Nonce
    nonce_bytes = os.urandom(16)
    nonce_b64 = base64.b64encode(nonce_bytes).decode('utf-8')

    # Hash PasswordDigest = Base64( SHA1( Nonce + Created + Password ) )
    timestamp_bytes = created_str.encode('utf-8')
    password_bytes = API_PASSWORD.encode('utf-8')
    
    sha1_hash = hashlib.sha1(nonce_bytes + timestamp_bytes + password_bytes).digest()
    digest_b64 = base64.b64encode(sha1_hash).decode('utf-8')

    # --- CONSTRUCTION XML ---
    req_uuid = str(uuid.uuid4())
    
    xml_payload = f"""<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:mes="http://economie.fgov.be/KBOpub/webservices/v1/messages" xmlns:dat="http://economie.fgov.be/KBOpub/webservices/v1/datamodel">
   <soapenv:Header>
      <wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd" xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
         <wsu:Timestamp>
            <wsu:Created>{created_str}</wsu:Created>
            <wsu:Expires>{expires_str}</wsu:Expires>
         </wsu:Timestamp>
         <wsse:UsernameToken>
            <wsse:Username>{API_USER}</wsse:Username>
            <wsse:Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordDigest">{digest_b64}</wsse:Password>
            <wsse:Nonce EncodingType="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0#Base64Binary">{nonce_b64}</wsse:Nonce>
            <wsu:Created>{created_str}</wsu:Created>
         </wsse:UsernameToken>
      </wsse:Security>
      <mes:RequestContext>
         <mes:Id>{req_uuid}</mes:Id>
         <mes:Language>fr</mes:Language>
      </mes:RequestContext>
   </soapenv:Header>
   <soapenv:Body>
      <mes:ReadEnterpriseRequest>
         <dat:EnterpriseNumber>{clean_num}</dat:EnterpriseNumber>
      </mes:ReadEnterpriseRequest>
   </soapenv:Body>
</soapenv:Envelope>"""

    headers = {
        'Content-Type': 'text/xml;charset=UTF-8',
        'SOAPAction': '', 
        'Connection': 'Keep-Alive',
        'User-Agent': 'Meti-Manager-Client/1.0'
    }

    try:
        # Envoi SÉCURISÉ (verify=True par défaut, donc on ne le met pas à False)
        response = requests.post(URL, data=xml_payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'xml')
            denom = soup.find('Denomination')
            desc = denom.find('Description', attrs={'Language': 'fr'}) if denom else None
            return {'success': True, 'denomination': desc.get_text(strip=True) if desc else "Nom inconnu"}
        else:
            return {'success': False, 'error': f"Erreur BCE: {response.status_code}"}

    except Exception as e:
        print(f"❌ Erreur critique : {e}")
        return {'success': False, 'error': str(e)}
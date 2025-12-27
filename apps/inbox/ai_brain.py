import openai
from django.conf import settings

def generate_reply(email_body, sender_name, tone="formal", custom_instructions=None):
    """
    Génère une réponse via OpenAI en prenant en compte des instructions spécifiques.
    """
    
    # 1. Définition du ton (Formel/Informel)
    if tone == "informal":
        prenom = sender_name.split(' ')[0] if sender_name else "cher client"
        tone_instruction = (
            f"RÈGLE IMPÉRATIVE : TU DOIS TUTOYER l'interlocuteur. "
            f"Commence par 'Salut {prenom},'. Ton amical et proche."
        )
    else:
        tone_instruction = (
            "RÈGLE IMPÉRATIVE : TU DOIS VOUVOYER l'interlocuteur. "
            f"Commence par 'Bonjour {sender_name},'. Ton formel et courtois."
        )

    # 2. Gestion des instructions personnalisées (Le "volant")
    user_guidance = ""
    if custom_instructions:
        user_guidance = f"""
        🔴 ATTENTION - INSTRUCTION SPÉCIFIQUE DE L'UTILISATEUR :
        L'utilisateur veut que tu respectes ceci dans ta réponse : "{custom_instructions}".
        C'est la priorité absolue.
        """

    # 3. Le Prompt
    system_prompt = f"""
    Tu es un assistant expert pour un cabinet comptable belge (Meti-Concept).
    
    CONSIGNES DE RÉDACTION :
    1. {tone_instruction}
    2. {user_guidance}
    3. Ne signe pas (signature automatique).
    4. NE METS PAS de "Sujet :" ou "Objet :".
    5. Sois concis.
    """

    user_message = f"Message reçu de {sender_name} :\n\n{email_body}"

    try:
        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo", 
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Erreur IA : {str(e)}"
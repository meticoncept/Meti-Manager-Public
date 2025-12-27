from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from django.utils.timezone import now

def generate_billable_pdf(buffer, prestations):
    """
    Génère un PDF professionnel (A4 Portrait) sans superposition.
    """
    # Marges de 2cm, espace utile = 17cm de large
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    elements = []
    styles = getSampleStyleSheet()

    # Style pour le texte dans le tableau (permet le retour à la ligne)
    cell_style = styles['Normal']
    cell_style.fontSize = 9

    # 1. En-tête
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=1, spaceAfter=20)
    elements.append(Paragraph("ANNEXE AUX HONORAIRES", title_style))
    elements.append(Paragraph(f"Édité le : {now().strftime('%d/%m/%Y à %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 1*cm))

    # 2. Données du tableau
    data = [['Date', 'Client', 'Prestation / Email', 'Durée', 'Montant']]
    
    total_amount = 0
    total_hours = 0

    for p in prestations:
        date_str = p.date_creation.strftime('%d/%m')
        
        # --- MODIFICATION INTELLIGENTE ICI ---
        if p.client:
            # Cas 1 : Vous avez réussi à lier un dossier Client
            client_raw_name = str(p.client)
        elif p.source_email:
            # Cas 2 : Pas de dossier, mais on a l'email source -> On prend l'expéditeur
            client_raw_name = p.source_email.sender_name
        else:
            # Cas 3 : Rien du tout
            client_raw_name = "Client Inconnu"
            
        client_name = client_raw_name[:25] # On coupe si trop long
        # -------------------------------------
        
        # IMPORTANT : On met la description dans un Paragraph
        desc_paragraph = Paragraph(p.title, cell_style)
        
        row = [
            date_str,
            client_name,
            desc_paragraph,
            f"{float(p.time_spent):g} h",
            f"{p.amount_manual} €"
        ]
        data.append(row)
        
        total_amount += p.amount_manual
        total_hours += float(p.time_spent)

    # Ligne de TOTAL
    data.append(['', '', 'TOTAL PÉRIODE', f"{total_hours:g} h", f"{total_amount:.2f} €"])

    # 3. Largeurs des colonnes (Total = 17cm pile poil)
    # Date (2) + Client (3.5) + Desc (6.5) + Temps (2) + Prix (3) = 17cm
    col_widths = [2*cm, 3.5*cm, 6.5*cm, 2*cm, 3*cm]

    table = Table(data, colWidths=col_widths)
    
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'), # Prix alignés à droite
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),   # Texte aligné en haut de la cellule
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -2), 0.5, colors.grey), # Lignes grises fines
        
        # Ligne de Total
        ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.black),
        ('TOPPADDING', (0, -1), (-1, -1), 10),
    ])
    
    table.setStyle(style)
    elements.append(table)

    # 4. Pied de page
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph("Document généré automatiquement par Meti-Manager.", styles['Italic']))

    doc.build(elements)
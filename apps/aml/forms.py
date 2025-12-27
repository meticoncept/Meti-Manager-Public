from django import forms
from .models import RiskAssessment, UboDeclaration

class RiskAssessmentForm(forms.ModelForm):
    class Meta:
        model = RiskAssessment
        fields = [
            'is_identity_verified', 
            'verification_date',     # Date de vérification
            'is_ppe',
            'is_high_risk_country',
            'is_resident_be',        # Résidence
            'is_sector_sensitive',
            'is_cash_intensive',
            'is_crypto_assets',      # Crypto
            'is_complex_structure',
            'has_met_physically',
            'is_new_activity',
            'manual_override',       # Forçage
            'commentaires'
        ]
        widgets = {
            'verification_date': forms.DateInput(attrs={'type': 'date'}),
            'commentaires': forms.Textarea(attrs={'rows': 3}),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Application du style Tailwind
        for field_name, field in self.fields.items():
            # Style pour les cases à cocher (Indigo)
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'h-5 w-5 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded cursor-pointer mr-2'
            # Style pour les zones de texte (Textarea)
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs['class'] = 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm'
            # Style par défaut pour les autres champs (Input, Date, Select)
            else:
                field.widget.attrs['class'] = 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm'

class UboDeclarationForm(forms.ModelForm):
    class Meta:
        model = UboDeclaration
        fields = [
            'type_beneficiaire',   # Le sélecteur PP / PM
            'prenom', 'nom', 'registre_national', # Champs Humain
            'denomination', 'numero_entreprise',  # Champs Société
            'pourcentage_parts', 'is_beneficiary'
        ]
        widgets = {
            # On ajoute l'ID et l'événement JS pour le basculement dynamique
            'type_beneficiaire': forms.Select(attrs={
                'id': 'id_type_beneficiaire', 
                'onchange': 'toggleUboFields()'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Style Tailwind
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'h-5 w-5 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded cursor-pointer'
            # On applique aussi le style aux listes déroulantes (Select)
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm'
            else:
                field.widget.attrs['class'] = 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm'
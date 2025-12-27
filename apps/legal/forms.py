from django import forms
from .models import CompanyWebConfig, BceConfig

class CompanyWebSettingsForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Mot de passe / Clé API", required=False)
    class Meta:
        model = CompanyWebConfig
        fields = ['username', 'password', 'is_active']

class BceSettingsForm(forms.ModelForm):
    """Formulaire pour les clés BCE du SPF Economie"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Votre mot de passe compliqué...'}), 
        label="Mot de passe BCE", 
        required=False
    )
    
    # Case à cocher pour basculer entre TEST (wsot...) et PROD (wsop...)
    use_production = forms.BooleanField(
        label="Utiliser l'environnement de PRODUCTION (Payant)", 
        required=False, 
        help_text="Décochez cette case pour utiliser le mode TEST (Acceptance)."
    )

    class Meta:
        model = BceConfig
        fields = ['username', 'password', 'use_production', 'is_active']
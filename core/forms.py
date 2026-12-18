from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q
from .models import Residence, User


def check_email_available(email, exclude_pk=None):
    """L'e-mail sert d'identifiant de connexion : il ne doit être ni l'e-mail
    ni l'identifiant d'un autre compte, sans tenir compte de la casse.
    Renvoie l'e-mail en minuscules."""
    email = email.lower()
    others = User.objects.all() if exclude_pk is None else User.objects.exclude(pk=exclude_pk)
    if others.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
        raise forms.ValidationError("Un compte existe déjà avec cet email.")
    return email


class JoinForm(UserCreationForm):
    invite_code = forms.CharField(label="Code résidence", max_length=12)
    email = forms.EmailField(label="Email")

    class Meta:
        model = User
        fields = ("invite_code", "display_name", "lot", "parking", "email", "password1", "password2")
        labels = {"display_name": "Votre nom", "lot": "Lot / appartement", "parking": "Place de parking"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Obligatoires pour les résidents seulement : le superuser opérateur n'a ni lot ni parking.
        for name in ("lot", "parking"):
            self.fields[name].required = True

    def clean_invite_code(self):
        code = self.cleaned_data["invite_code"].strip().upper()
        try:
            self.residence = Residence.objects.get(invite_code=code)
        except Residence.DoesNotExist:
            raise forms.ValidationError("Code inconnu. Vérifiez le courrier reçu dans votre boîte aux lettres.")
        return code

    def clean_email(self):
        return check_email_available(self.cleaned_data["email"])

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.residence = self.residence
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("display_name", "lot", "parking", "notify_by_email", "notify_incidents", "notify_alerts", "notify_replies")
        labels = {"display_name": "Votre nom", "lot": "Lot / appartement", "parking": "Place de parking"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("lot", "parking"):
            self.fields[name].required = True

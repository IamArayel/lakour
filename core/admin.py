from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from .forms import check_email_available
from .models import Residence, ResidenceModule, User


class ModuleInline(admin.TabularInline):
    model = ResidenceModule
    extra = 0


@admin.register(Residence)
class ResidenceAdmin(admin.ModelAdmin):
    list_display = ("name", "invite_code", "created_at")
    inlines = [ModuleInline]


class AdminUserCreateForm(UserCreationForm):
    """Création depuis l'admin : email et mot de passe obligatoires.
    L'identifiant de connexion (username) est automatiquement l'email,
    comme pour les inscriptions via le code résidence."""

    class Meta:
        model = User
        fields = ("email", "display_name", "lot", "parking", "residence")

    email = forms.EmailField(label="Email", required=True)

    def clean_email(self):
        return check_email_available(self.cleaned_data["email"])

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class AdminUserChangeForm(UserChangeForm):
    """Modification depuis l'admin : l'email reste obligatoire, et l'identifiant
    de connexion suit l'email quand l'admin le change. Seul l'admin peut
    modifier l'email (le profil résident ne le propose pas)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"]
        # Email inchangé : on ne touche à rien (ex. superuser créé par createsuperuser, identifiant distinct).
        if "email" not in self.changed_data:
            return email
        return check_email_available(email, exclude_pk=self.instance.pk)

    def save(self, commit=True):
        if "email" in self.changed_data:
            self.instance.username = self.cleaned_data["email"]
        return super().save(commit)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = AdminUserCreateForm
    form = AdminUserChangeForm
    readonly_fields = ("username",)  # dérivé de l'email, voir AdminUserChangeForm
    list_display = ("display_name", "email", "lot", "residence", "is_staff")
    fieldsets = UserAdmin.fieldsets + (("Résidence", {"fields": ("residence", "display_name", "lot", "parking", "notify_by_email")}),)
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "display_name", "lot", "parking", "residence", "password1", "password2"),
        }),
    )


from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class KasirCreationForm(UserCreationForm):

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
        )

    def save(self, commit=True):
        user = super().save(commit=False)

        user.role = User.Role.KASIR
        user.is_staff = False
        user.is_superuser = False
        user.must_change_password = True

        if commit:
            user.save()

        return user


class KasirUpdateForm(forms.ModelForm):

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'is_active',
        )

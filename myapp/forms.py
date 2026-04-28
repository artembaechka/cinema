from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
        labels = {
            "username": "Логин",
        }


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Email",
        }


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("phone", "avatar")
        labels = {
            "phone": "Телефон",
            "avatar": "Аватар",
        }


class BalanceTopUpForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=1,
        label="Сумма пополнения",
    )

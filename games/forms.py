from django import forms
from .models import Game, Review, Comment, Profile
from PIL import Image, UnidentifiedImageError

class GameForm(forms.ModelForm):

    rating = forms.DecimalField(
        min_value=0,
        max_value=10,
        max_digits=3,
        decimal_places=1,
        widget=forms.NumberInput(
            attrs={
                "class": "form-input",
                "min": "0",
                "max": "10",
                "step": "0.1",
            }
        )
    )

    class Meta:
        model = Game
        fields = [
            "title",
            "description",
            "release_date",
            "developer",
            "publisher",
            "rating",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-input"}),
            "description": forms.Textarea(
                attrs={"class": "form-input", "rows": 5}
            ),
            "release_date": forms.DateInput(
                attrs={"class": "form-input", "type": "date"}
            ),
            "developer": forms.TextInput(attrs={"class": "form-input"}),
            "publisher": forms.TextInput(attrs={"class": "form-input"}),
        }

class ReviewForm(forms.ModelForm):

    class Meta:
        model = Review
        fields = ["body", "rating"]
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 5,
                    "placeholder": "Write your review...",
                }
            ),
            "rating": forms.NumberInput(
                attrs={
                    "class": "form-input",
                    "min": "0",
                    "max": "10",
                    "step": "0.1",
                }
            ),
        }

class CommentForm(forms.ModelForm):

    class Meta:
        model = Comment
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 3,
                    "placeholder": "Write a comment...",
                }
            ),
        }

class ProfileForm(forms.ModelForm):
    
    class Meta:
        model = Profile
        fields = [
            "display_name",
            "bio",
            "avatar",
        ]

        widgets = {
            "display_name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Enter your display name...",
                }
            ),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-input",
                    "rows": 5,
                    "placeholder": "Tell us about yourself...",
                }
            ),
            "avatar": forms.ClearableFileInput(
                attrs={
                    "class": "form-input",
                    "accept": "image/jpeg,image/png,image/webp",
                }
            ),
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")

        if not avatar:
            return avatar

        if avatar.size > 2 * 1024 * 1024:
            raise forms.ValidationError(
                "Image size must not exceed 2 MB."
            )

        try:
            avatar.seek(0)

            with Image.open(avatar) as image:
                allowed_formats = ["JPEG", "PNG", "WEBP"]
 
                if image.format not in allowed_formats:
                    raise forms.ValidationError(
                        "Only JPEG, PNG, and WebP images are allowed."
                    )

                image.verify()

        except forms.ValidationError:
            raise

        except (
            UnidentifiedImageError,
            OSError,
            Image.DecompressionBombError,
        ):
            raise forms.ValidationError(
                "Please upload a valid JPEG, PNG, or WebP image."
            )

        finally:
            avatar.seek(0)

        return avatar

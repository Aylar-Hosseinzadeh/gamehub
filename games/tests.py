import tempfile
import shutil

from datetime import date
from decimal import Decimal

from io import BytesIO
from PIL import Image

from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .forms import GameForm, ReviewForm, CommentForm, ProfileForm
from .models import Game, Review, Comment, Profile

class GameModelTests(TestCase):
    
    def setUp(self):
        self.game = Game.objects.create(
            title="Hades",
            description="A rogue-like dungeon crawler.",
            release_date=date(2020, 9, 17),
            developer="Supergiant Games",
            publisher="Supergiant Games",
            rating=Decimal("9.2")
        )
    
    def test_game_creation(self):
        self.assertEqual(self.game.title, "Hades")
        self.assertEqual(self.game.developer, "Supergiant Games")
        self.assertEqual(self.game.rating, Decimal("9.2"))

    def test_game_str(self):
        self.assertEqual(str(self.game), "Hades")

    def test_game_timestamps(self):
        self.assertIsNotNone(self.game.created_at)
        self.assertIsNotNone(self.game.updated_at)


class ProfileModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="profile_user",
            password="testpassword123"
        )

        self.profile = self.user.profile

        self.profile.display_name = "Aylar"
        self.profile.bio = "I love video games."
        self.profile.save()

    def test_profile_creation(self):
        self.assertEqual(self.profile.user, self.user)

    def test_profile_str(self):
        self.assertEqual(
            str(self.profile),
            "profile_user's profile"
        )

    def test_profile_one_to_one_relationship(self):
        self.assertEqual(self.user.profile, self.profile)

    def test_library_is_private_by_default(self):
        user = User.objects.create_user(
            username="private_user",
            password="testpassword123"
        )

        self.assertFalse(user.profile.is_library_public)

    def test_profile_timestamps(self):
        self.assertIsNotNone(self.profile.created_at)
        self.assertIsNotNone(self.profile.updated_at)

    def test_profile_optional_fields(self):
        user = User.objects.create_user(
            username="empty_profile_user",
            password="testpassword123"
        )

        profile = user.profile

        self.assertEqual(profile.display_name, "")
        self.assertEqual(profile.bio, "")
        self.assertFalse(profile.avatar)

class ProfileSignalTests(TestCase):

    def test_profile_is_created_automatically(self):
        user = User.objects.create_user(
            username="signal_user",
            password="testpassword123"
        )

        self.assertTrue(
            Profile.objects.filter(user=user).exists()
        )

        self.assertEqual(
            Profile.objects.filter(user=user).count(),
            1
        )

    def test_updating_user_does_not_create_another_profile(self):
        user = User.objects.create_user(
            username="update_user",
            password="testpassword123"
        )

        user.first_name = "Aylar"
        user.save()

        self.assertEqual(
            Profile.objects.filter(user=user).count(),
            1
        )

    def test_existing_profile_is_not_overwritten(self):
        user = User.objects.create_user(
            username="preserve_user",
            password="testpassword123"
        )

        user.profile.display_name = "My Display Name"
        user.profile.save()

        user.first_name = "Updated"
        user.save()

        user.profile.refresh_from_db()

        self.assertEqual(
            user.profile.display_name,
            "My Display Name"
        )

class HomeViewTests(TestCase):
    
    def test_home_page_status_code(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)

    def test_home_page_template(self):
        response = self.client.get(reverse("home"))

        self.assertTemplateUsed(response, "games/home.html")

    def test_home_page_content(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, "Welcome to GameHub")


class GameListViewTests(TestCase):

    def setUp(self):
        self.game = Game.objects.create(
            title="Hades",
            description="A rogue-like dungeon crawler.",
            release_date=date(2020, 9, 17),
            developer="Supergiant Games",
            publisher="Supergiant Games",
            rating=Decimal("9.2")
        )

    def test_game_list_status_code(self):
        response = self.client.get(reverse("game_list"))

        self.assertEqual(response.status_code, 200)

    def test_game_list_template(self):
        response = self.client.get(reverse("game_list"))

        self.assertTemplateUsed(response, "games/game_list.html")

    def test_game_list_contains_game(self):
        response = self.client.get(reverse("game_list"))

        self.assertContains(response, "Hades")

    def test_game_list_pagination(self):

        Game.objects.create(
            title="Hollow Knight",
            description="A challenging action adventure.",
            release_date=date(2017, 2, 24),
            developer="Team Cherry",
            publisher="Team Cherry",
            rating=Decimal("9.1")
        )

        Game.objects.create(
            title="Celeste",
            description="A platforming adventure.",
            release_date=date(2018, 1, 25),
            developer="Maddy Makes Games",
            publisher="Maddy Makes Games",
            rating=Decimal("9.0")
        )

        response = self.client.get(reverse("game_list"))

        games = response.context["games"]

        self.assertEqual(games.paginator.num_pages, 2)
        self.assertEqual(len(games), 2)

    def test_game_list_second_page(self):

        Game.objects.create(
            title="Hollow Knight",
            description="A challenging action adventure.",
            release_date=date(2017, 2, 24),
            developer="Team Cherry",
            publisher="Team Cherry",
            rating=Decimal("9.1")
        )

        Game.objects.create(
            title="Celeste",
            description="A platforming adventure.",
            release_date=date(2018, 1, 25),
            developer="Maddy Makes Games",
            publisher="Maddy Makes Games",
            rating=Decimal("9.0")
        )

        response = self.client.get(
            reverse("game_list"),
            {"page": 2}
        )

        games = response.context["games"]

        self.assertEqual(games.number, 2)
        self.assertEqual(len(games), 1)


class GameDetailViewTests(TestCase):

    def setUp(self):
        self.game = Game.objects.create(
            title="Hades",
            description="A rogue-like dungeon crawler.",
            release_date=date(2020, 9, 17),
            developer="Supergiant Games",
            publisher="Supergiant Games",
            rating=Decimal("9.2")
        )

    def test_game_detail_status_code(self):

        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 200)

    def test_game_detail_template(self):

        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertTemplateUsed(response, "games/detail.html")

    def test_game_detail_content(self):

        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertContains(response, "Hades")
        self.assertContains(response, "Supergiant Games")

    def test_game_detail_context(self):

        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertEqual(response.context["game"], self.game)

    def test_game_detail_not_found(self):

        response = self.client.get(
            reverse("game_detail", args=[99999])
        )

        self.assertEqual(response.status_code, 404)
    
    def test_empty_reviews_message_is_displayed(self):
        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertContains(
            response,
            "No reviews yet. Be the first to review this game!"
        )

    def test_empty_comments_message_is_displayed(self):
        reviewer = User.objects.create_user(
            username="empty_review_user",
            password="testpassword123"
        )

        Review.objects.create(
            game=self.game,
            user=reviewer,
            body="A test review.",
            rating=Decimal("9.0")
        )

        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertContains(response, "No comments yet.")

    def test_review_author_links_to_profile(self):
        reviewer = User.objects.create_user(
            username="review_author",
            password="testpassword123"
        )

        Review.objects.create(
            game=self.game,
            user=reviewer,
            body="A test review.",
            rating=Decimal("9.0")
        )

        response = self.client.get(
            reverse("game_detail", args=[self.game.pk])
        )

        profile_url = reverse(
            "profile_detail",
            args=["review_author"]
        )

        self.assertContains(response, f'href="{profile_url}"')
        self.assertContains(response, "review_author")

class GameURLTests(TestCase):

    def test_home_url(self):
        self.assertEqual(reverse("home"), "/")

    def test_game_list_url(self):
        self.assertEqual(reverse("game_list"), "/games/")

    def test_game_detail_url(self):
        self.assertEqual(
            reverse("game_detail", args=[1]),
            "/games/1/"
        )

class AuthenticationTests(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username="aylar",
            password="testpassword123"
        )

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "aylar",
                "password": "testpassword123",
            }
        )

        self.assertRedirects(
            response,
            reverse("game_list")
        )

        self.assertTrue(
            response.wsgi_request.user.is_authenticated
        )

    def test_login_with_invalid_credentials(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "aylar",
                "password": "wrongpassword",
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.wsgi_request.user.is_authenticated
        )

    def test_logout_with_post(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(
            response,
            reverse("game_list")
        )

        self.assertFalse(
            response.wsgi_request.user.is_authenticated
        )

    def test_logout_rejects_get(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 405)

class LibraryAuthorizationTests(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username="aylar",
            password="testpassword123"
        )

        self.other_user = User.objects.create_user(
            username="other_user",
            password="testpassword123"
        )

        self.game = Game.objects.create(
            title="Hades",
            description="A rogue-like dungeon crawler.",
            release_date=date(2020, 9, 17),
            developer="Supergiant Games",
            publisher="Supergiant Games",
            rating=Decimal("9.2")
        )

    def test_guest_cannot_add_game_to_library(self):
        response = self.client.post(
            reverse("add_to_library", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            self.game.users.filter(pk=self.user.pk).exists()
        )

    def test_guest_cannot_remove_game_from_library(self):
        response = self.client.post(
            reverse("remove_from_library", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 302)

    def test_authenticated_user_can_add_game_to_library(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("add_to_library", args=[self.game.pk])
        )

        self.assertRedirects(
            response,
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertTrue(
            self.game.users.filter(pk=self.user.pk).exists()
        )

    def test_authenticated_user_can_remove_game_from_library(self):
        self.game.users.add(self.user)

        self.client.force_login(self.user)

        response = self.client.post(
            reverse("remove_from_library", args=[self.game.pk])
        )

        self.assertRedirects(
            response,
            reverse("game_detail", args=[self.game.pk])
        )

        self.assertFalse(
            self.game.users.filter(pk=self.user.pk).exists()
        )

    def test_user_cannot_remove_game_from_another_users_library(self):
        self.game.users.add(self.other_user)

        self.client.force_login(self.user)

        self.client.post(
            reverse("remove_from_library", args=[self.game.pk])
        )

        self.assertTrue(
            self.game.users.filter(pk=self.other_user.pk).exists()
        )

    def test_add_to_library_rejects_get(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("add_to_library", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 405)

    def test_remove_from_library_rejects_get(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("remove_from_library", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 405)

class AddGameAuthorizationTests(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username="normal_user",
            password="testpassword123"
        )

        self.staff_user = User.objects.create_user(
            username="staff_user",
            password="testpassword123",
            is_staff=True
        )

        self.game_data = {
            "title": "Hollow Knight",
            "description": "A challenging action adventure.",
            "release_date": "2017-02-24",
            "developer": "Team Cherry",
            "publisher": "Team Cherry",
            "rating": "9.1",
        }

    def test_guest_cannot_access_add_game(self):
        response = self.client.get(
            reverse("game_add")
        )

        self.assertEqual(response.status_code, 302)

    def test_normal_user_cannot_access_add_game(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("game_add")
        )

        self.assertEqual(response.status_code, 302)

    def test_staff_user_can_access_add_game(self):
        self.client.force_login(self.staff_user)

        response = self.client.get(
            reverse("game_add")
        )

        self.assertEqual(response.status_code, 200)

    def test_staff_user_can_create_game(self):
        self.client.force_login(self.staff_user)

        response = self.client.post(
            reverse("game_add"),
            self.game_data
        )

        self.assertRedirects(
            response,
            reverse("game_list")
        )

        self.assertTrue(
            Game.objects.filter(title="Hollow Knight").exists()
        )

    def test_normal_user_cannot_create_game(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("game_add"),
            self.game_data
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Game.objects.filter(title="Hollow Knight").exists()
        )

class CSRFSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="csrf_user",
            password="testpassword123"
        )

        self.staff_user = User.objects.create_user(
            username="csrf_staff",
            password="testpassword123",
            is_staff=True
        )

        self.game = Game.objects.create(
            title="Hades",
            description="A rogue-like dungeon crawler.",
            release_date=date(2020, 9, 17),
            developer="Supergiant Games",
            publisher="Supergiant Games",
            rating=Decimal("9.2")
        )

        self.review = Review.objects.create(
            game=self.game,
            user=self.user,
            body="CSRF test review.",
            rating=Decimal("9.0")
        )

        self.comment = Comment.objects.create(
            review=self.review,
            user=self.user,
            body="CSRF test comment."
        )

        self.csrf_client = Client(enforce_csrf_checks=True)
        
    def test_login_rejects_post_without_csrf_token(self):

        response = self.csrf_client.post(
            reverse("login"),
            {
                "username": "csrf_user",
                "password": "testpassword123",
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_logout_rejects_post_without_csrf_token(self):

        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("logout")
        )

        self.assertEqual(response.status_code, 403)

    def test_add_to_library_rejects_post_without_csrf_token(self):

        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("add_to_library", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 403)

    def test_remove_from_library_rejects_post_without_csrf_token(self):

        self.game.users.add(self.user)

        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("remove_from_library", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 403)

    def test_add_game_rejects_post_without_csrf_token(self):

        self.csrf_client.force_login(self.staff_user)

        response = self.csrf_client.post(
            reverse("game_add"),
            {
                "title": "Hollow Knight",
                "description": "A challenging action adventure.",
                "release_date": "2017-02-24",
                "developer": "Team Cherry",
                "publisher": "Team Cherry",
                "rating": "9.1",
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_valid_csrf_token_allows_library_operation(self):

        self.csrf_client.force_login(self.user)

        detail_url = reverse(
            "game_detail",
            args=[self.game.pk]
        )

        response = self.csrf_client.get(detail_url)

        csrf_token = response.cookies["csrftoken"].value

        response = self.csrf_client.post(
            reverse("add_to_library", args=[self.game.pk]),
            HTTP_X_CSRFTOKEN=csrf_token
        )

        self.assertRedirects(
            response,
            detail_url
        )

        self.assertTrue(
            self.game.users.filter(pk=self.user.pk).exists()
        )


    def test_add_review_rejects_post_without_csrf_token(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("add_review", args=[self.game.pk]),
            {
                "body": "New review",
                "rating": "8.0",
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_edit_review_rejects_post_without_csrf_token(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("edit_review", args=[self.game.pk]),
            {
                "body": "Updated review",
                "rating": "8.0",
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_delete_review_rejects_post_without_csrf_token(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("delete_review", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 403)

    def test_add_comment_rejects_post_without_csrf_token(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse(
                "add_comment",
                args=[self.game.pk, self.review.pk]
            ),
            {"body": "New comment"}
        )

        self.assertEqual(response.status_code, 403)

    def test_edit_comment_rejects_post_without_csrf_token(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse(
                "edit_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            ),
            {"body": "Updated comment"}
        )

        self.assertEqual(response.status_code, 403)

    def test_delete_comment_rejects_post_without_csrf_token(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse(
                "delete_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            )
        )

        self.assertEqual(response.status_code, 403)

class GameInputValidationTests(TestCase):
    
    def setUp(self):
        self.game = Game.objects.create(
            title="Hades",
            description="A rogue-like dungeon crawler.",
            release_date=date(2020, 9, 17),
            developer="Supergiant Games",
            publisher="Supergiant Games",
            rating=Decimal("9.2")
        )

        self.second_game = Game.objects.create(
            title="Celeste",
            description="A platforming adventure.",
            release_date=date(2018, 1, 25),
            developer="Maddy Makes Games",
            publisher="Maddy Makes Games",
            rating=Decimal("8.5")
        )

    def test_valid_rating_filter(self):

        response = self.client.get(
            reverse("game_list"),
            {"rating": "9.0"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["games"].paginator.count,
            1
        )

    def test_invalid_rating_filter_does_not_crash(self):

        response = self.client.get(
            reverse("game_list"),
            {"rating": "abc"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["games"].paginator.count,
            2
        )

    def test_rating_filter_rejects_out_of_range_values(self):

        for rating in ["-1", "11"]:
            with self.subTest(rating=rating):

                response = self.client.get(
                    reverse("game_list"),
                    {"rating": rating}
                )

                self.assertEqual(response.status_code, 200)

                self.assertEqual(
                    response.context["games"].paginator.count,
                    2
                )

    def test_game_form_rejects_rating_above_10(self):

        form = GameForm(
            data={
                "title": "Test Game",
                "description": "Test description.",
                "release_date": "2020-01-01",
                "developer": "Test Developer",
                "publisher": "Test Publisher",
                "rating": "11",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_game_form_rejects_negative_rating(self):

        form = GameForm(
            data={
                "title": "Test Game",
                "description": "Test description.",
                "release_date": "2020-01-01",
                "developer": "Test Developer",
                "publisher": "Test Publisher",
                "rating": "-1",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

class DatabaseOptimizationTests(TestCase):
    
    def setUp(self):
        self.user1 = User.objects.create_user(
            username="user1",
            password="testpassword123"
        )

        self.user2 = User.objects.create_user(
            username="user2",
            password="testpassword123"
        )

        self.game1 = Game.objects.create(
            title="Game One",
            description="First test game.",
            release_date=date(2020, 1, 1),
            developer="Developer One",
            publisher="Publisher One",
            rating=Decimal("9.0")
        )

        self.game2 = Game.objects.create(
            title="Game Two",
            description="Second test game.",
            release_date=date(2021, 1, 1),
            developer="Developer Two",
            publisher="Publisher Two",
            rating=Decimal("8.5")
        )

        self.game3 = Game.objects.create(
            title="Game Three",
            description="Third test game.",
            release_date=date(2022, 1, 1),
            developer="Developer Three",
            publisher="Publisher Three",
            rating=Decimal("8.0")
        )

        self.game1.users.add(self.user1)
        self.game2.users.add(self.user2)

    def test_without_prefetch_related(self):

        with self.assertNumQueries(4):

            games = Game.objects.all()

            for game in games:
                list(game.users.all())

    def test_with_prefetch_related(self):

        with self.assertNumQueries(2):

            games = Game.objects.prefetch_related("users")

            for game in games:
                list(game.users.all())

class CommentTests(TestCase):

    def setUp(self):
        self.user1 = User.objects.create_user(
            username="comment_user1",
            password="testpassword123"
        )

        self.user2 = User.objects.create_user(
            username="comment_user2",
            password="testpassword123"
        )

        self.game = Game.objects.create(
            title="Test Game",
            description="Test description.",
            release_date=date(2020, 1, 1),
            developer="Test Developer",
            publisher="Test Publisher",
            rating=Decimal("9.0")
        )

        self.review = Review.objects.create(
            game=self.game,
            user=self.user1,
            body="A great game.",
            rating=Decimal("9.0")
        )

        self.comment = Comment.objects.create(
            review=self.review,
            user=self.user1,
            body="My first comment."
        )

    def test_comment_form_accepts_valid_body(self):
        form = CommentForm(
            data={"body": "This is a valid comment."}
        )

        self.assertTrue(form.is_valid())

    def test_guest_cannot_add_comment(self):
        response = self.client.post(
            reverse(
                "add_comment",
                args=[self.game.pk, self.review.pk]
            ),
            {"body": "Guest comment"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Comment.objects.count(), 1)

    def test_authenticated_user_can_add_comment(self):
        self.client.login(
            username="comment_user2",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "add_comment",
                args=[self.game.pk, self.review.pk]
            ),
            {"body": "New comment"}
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Comment.objects.count(), 2)

    def test_owner_can_edit_comment(self):
        self.client.login(
            username="comment_user1",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "edit_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            ),
            {"body": "Updated comment"}
        )

        self.assertEqual(response.status_code, 302)

        self.comment.refresh_from_db()

        self.assertEqual(
            self.comment.body,
            "Updated comment"
        )

    def test_user_cannot_edit_another_users_comment(self):
        self.client.login(
            username="comment_user2",
            password="testpassword123"
        )

        response = self.client.get(
            reverse(
                "edit_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_can_delete_comment(self):
        self.client.login(
            username="comment_user1",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "delete_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Comment.objects.filter(pk=self.comment.pk).exists()
        )

    def test_get_request_cannot_delete_comment(self):
        self.client.login(
            username="comment_user1",
            password="testpassword123"
        )

        response = self.client.get(
            reverse(
                "delete_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            )
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(
            Comment.objects.filter(pk=self.comment.pk).exists()
        )


    def test_owner_can_open_edit_comment(self):
        self.client.login(
            username="comment_user1",
            password="testpassword123"
        )

        response = self.client.get(
            reverse(
                "edit_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_delete_comment(self):
        self.client.login(
            username="comment_user2",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "delete_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Comment.objects.filter(pk=self.comment.pk).exists()
        )

    def test_get_request_cannot_add_comment(self):
        self.client.login(
            username="comment_user1",
            password="testpassword123"
        )

        response = self.client.get(
            reverse(
                "add_comment",
                args=[self.game.pk, self.review.pk]
            )
        )

        self.assertEqual(response.status_code, 405)

    def test_comment_cannot_be_added_to_wrong_game(self):
        other_game = Game.objects.create(
            title="Another Game",
            description="Another description.",
            release_date=date(2021, 1, 1),
            developer="Another Developer",
            publisher="Another Publisher",
            rating=Decimal("8.0")
        )

        self.client.login(
            username="comment_user2",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "add_comment",
                args=[other_game.pk, self.review.pk]
            ),
            {"body": "Wrong game comment"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Comment.objects.count(), 1)

    def test_empty_comment_is_not_created(self):
        self.client.login(
            username="comment_user2",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "add_comment",
                args=[self.game.pk, self.review.pk]
            ),
            {"body": ""}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Comment.objects.count(), 1)

        self.assertContains(
            response,
            "This field is required.")

    def test_put_request_cannot_edit_comment(self):
        self.client.login(
            username="comment_user1",
            password="testpassword123"
        )

        response = self.client.put(
            reverse(
                "edit_comment",
                args=[
                    self.game.pk,
                    self.review.pk,
                    self.comment.pk
                ]
            ),
            {"body": "Unexpected update"}
        )

        self.assertEqual(response.status_code, 405)
    
    def test_success_message_displayed_after_comment_submission(self):
        self.client.login(
            username="comment_user2",
            password="testpassword123"
        )

        response = self.client.post(
            reverse(
                "add_comment",
                args=[self.game.pk, self.review.pk]
            ),
            {"body": "A newly submitted comment."},
            follow=True
        )

        self.assertContains(
            response,
            "Your comment has been submitted successfully."
        )

class ReviewSecurityTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="review_owner",
            password="testpassword123"
        )

        self.other_user = User.objects.create_user(
            username="review_other",
            password="testpassword123"
        )

        self.game = Game.objects.create(
            title="Review Test Game",
            description="Test description.",
            release_date=date(2020, 1, 1),
            developer="Test Developer",
            publisher="Test Publisher",
            rating=Decimal("9.0")
        )

        self.review = Review.objects.create(
            game=self.game,
            user=self.owner,
            body="Original review.",
            rating=Decimal("9.0")
        )

    def test_guest_cannot_add_review(self):
        response = self.client.post(
            reverse("add_review", args=[self.game.pk]),
            {
                "body": "Guest review",
                "rating": "8.0",
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Review.objects.count(), 1)

    def test_owner_can_open_edit_review(self):
        self.client.login(
            username="review_owner",
            password="testpassword123"
        )

        response = self.client.get(
            reverse("edit_review", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 200)

    def test_owner_can_update_review(self):
        self.client.login(
            username="review_owner",
            password="testpassword123"
        )

        response = self.client.post(
            reverse("edit_review", args=[self.game.pk]),
            {
                "body": "Updated review.",
                "rating": "8.5",
            }
        )

        self.assertEqual(response.status_code, 302)

        self.review.refresh_from_db()

        self.assertEqual(self.review.body, "Updated review.")
        self.assertEqual(self.review.rating, Decimal("8.5"))

    def test_other_user_cannot_edit_review(self):
        self.client.login(
            username="review_other",
            password="testpassword123"
        )

        response = self.client.get(
            reverse("edit_review", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_delete_review(self):
        self.client.login(
            username="review_other",
            password="testpassword123"
        )

        response = self.client.post(
            reverse("delete_review", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Review.objects.filter(pk=self.review.pk).exists()
        )

    def test_get_request_cannot_delete_review(self):
        self.client.login(
            username="review_owner",
            password="testpassword123"
        )

        response = self.client.get(
            reverse("delete_review", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 405)

        self.assertTrue(
            Review.objects.filter(pk=self.review.pk).exists()
        )

    def test_get_request_cannot_add_review(self):
        self.client.login(
            username="review_owner",
            password="testpassword123"
        )

        response = self.client.get(
            reverse("add_review", args=[self.game.pk])
        )

        self.assertEqual(response.status_code, 405)

    def test_duplicate_review_is_not_created(self):
        self.client.login(
            username="review_owner",
            password="testpassword123"
        )

        response = self.client.post(
            reverse("add_review", args=[self.game.pk]),
            {
                "body": "Duplicate review.",
                "rating": "8.0",
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Review.objects.count(), 1)

    def test_invalid_review_is_not_created(self):
        self.client.login(
            username="review_other",
            password="testpassword123"
        )

        response = self.client.post(
            reverse("add_review", args=[self.game.pk]),
            {
                "body": "Invalid review.",
                "rating": "11",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Review.objects.count(), 1)

        self.assertContains(
            response,
            "Ensure this value is less than or equal to 10.")

    def test_put_request_cannot_edit_review(self):
        self.client.login(
            username="review_owner",
            password="testpassword123"
        )

        response = self.client.put(
            reverse("edit_review", args=[self.game.pk]),
            {"body": "Unexpected update"}
        )

        self.assertEqual(response.status_code, 405)

    def test_success_message_displayed_after_review_submission(self):
        self.client.login(
            username="review_other",
            password="testpassword123"
        )

        response = self.client.post(
            reverse("add_review", args=[self.game.pk]),
            {
                "body": "A newly submitted review.",
                "rating": "8.5",
            },
            follow=True
        )

        self.assertContains(
            response,
            "Your review has been submitted successfully."
        )

class ProfileFormTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="avatar_test_user",
            password="testpassword123"
        )

        self.profile = self.user.profile

    def create_test_image(self, image_format="PNG"):
        image_file = BytesIO()

        Image.new(
            "RGB",
            (100, 100),
            color="purple"
        ).save(image_file, format=image_format)

        image_file.seek(0)

        extension = image_format.lower()

        if extension == "jpeg":
            extension = "jpg"

        return SimpleUploadedFile(
            f"test_avatar.{extension}",
            image_file.read(),
            content_type=f"image/{extension}"
        )

    def create_form(self, avatar):
        return ProfileForm(
            data={
                "display_name": "Test User",
                "bio": "Testing avatar validation."
            },
            files={
                "avatar": avatar
            },
            instance=self.profile
        )

    def test_valid_jpeg_is_accepted(self):
        form = self.create_form(
            self.create_test_image("JPEG")
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_valid_png_is_accepted(self):
        form = self.create_form(
            self.create_test_image("PNG")
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_valid_webp_is_accepted(self):
        form = self.create_form(
            self.create_test_image("WEBP")
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_file_larger_than_2_mb_is_rejected(self):
        large_file = SimpleUploadedFile(
            "large_avatar.jpg",
            b"x" * (2 * 1024 * 1024 + 1),
            content_type="image/jpeg"
        )

        form = self.create_form(large_file)

        self.assertFalse(form.is_valid())
        self.assertIn("avatar", form.errors)

    def test_fake_image_file_is_rejected(self):
        fake_file = SimpleUploadedFile(
            "fake_avatar.jpg",
            b"This is not an image.",
            content_type="image/jpeg"
        )

        form = self.create_form(fake_file)

        self.assertFalse(form.is_valid())
        self.assertIn("avatar", form.errors)

    def test_corrupted_image_is_rejected(self):
        corrupted_file = SimpleUploadedFile(
            "corrupted.png",
            b"\x89PNG\r\n\x1a\ninvalid image data",
            content_type="image/png"
        )

        form = self.create_form(corrupted_file)

        self.assertFalse(form.is_valid())
        self.assertIn("avatar", form.errors)

    def test_gif_image_is_rejected(self):
        form = self.create_form(
            self.create_test_image("GIF")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("avatar", form.errors)

class AvatarLifecycleTests(TestCase):

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()

        self.media_override = override_settings(
            MEDIA_ROOT=self.temp_media
        )
        self.media_override.enable()

        self.user = User.objects.create_user(
            username="avatar_owner",
            password="testpassword123"
        )

        self.profile = self.user.profile

        self.url = reverse(
            "edit_profile",
            args=["avatar_owner"]
        )

        self.client.force_login(self.user)

    def tearDown(self):
        self.media_override.disable()
        shutil.rmtree(self.temp_media)

    def create_test_image(self, color, image_format="PNG"):
        image_file = BytesIO()

        Image.new(
            "RGB",
            (100, 100),
            color=color
        ).save(image_file, format=image_format)

        image_file.seek(0)

        extension = image_format.lower()

        if extension == "jpeg":
            extension = "jpg"

        return SimpleUploadedFile(
            f"avatar.{extension}",
            image_file.read(),
            content_type=f"image/{extension}"
        )

    def test_avatar_upload_saves_file(self):
        avatar = self.create_test_image("purple")

        response = self.client.post(
            self.url,
            {
                "display_name": "Avatar Owner",
                "bio": "Testing avatar upload.",
                "avatar": avatar,
            }
        )

        self.assertEqual(response.status_code, 302)

        self.profile.refresh_from_db()

        self.assertTrue(self.profile.avatar)

        self.assertTrue(
            self.profile.avatar.storage.exists(
                self.profile.avatar.name
            )
        )

    def test_avatar_replacement_deletes_old_file(self):
        old_avatar = self.create_test_image("red")

        self.profile.avatar.save(
            "old_avatar.png",
            old_avatar,
            save=True
        )

        old_avatar_name = self.profile.avatar.name

        new_avatar = self.create_test_image("blue")

        response = self.client.post(
            self.url,
            {
                "display_name": "Avatar Owner",
                "bio": "Replacing avatar.",
                "avatar": new_avatar,
            }
        )

        self.assertEqual(response.status_code, 302)

        self.profile.refresh_from_db()

        self.assertNotEqual(
            self.profile.avatar.name,
            old_avatar_name
        )

        self.assertFalse(
            self.profile.avatar.storage.exists(
                old_avatar_name
            )
        )

        self.assertTrue(
            self.profile.avatar.storage.exists(
                self.profile.avatar.name
            )
        )

    def test_avatar_clear_deletes_old_file(self):
        avatar = self.create_test_image("green")

        self.profile.avatar.save(
            "avatar_to_delete.png",
            avatar,
            save=True
        )

        old_avatar_name = self.profile.avatar.name

        response = self.client.post(
            self.url,
            {
                "display_name": "Avatar Owner",
                "bio": "Removing avatar.",
                "avatar-clear": "on"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.profile.refresh_from_db()

        self.assertFalse(self.profile.avatar)

        self.assertFalse(
            self.profile.avatar.storage.exists(
                old_avatar_name
            )
        )

    def test_invalid_avatar_keeps_old_file(self):
        old_avatar = self.create_test_image("red")

        self.profile.avatar.save(
            "existing_avatar.png",
            old_avatar,
            save=True
        )

        old_avatar_name = self.profile.avatar.name

        invalid_avatar = SimpleUploadedFile(
            "fake.png",
            b"This is not an image.",
            content_type="image/png"
        )

        response = self.client.post(
            self.url,
            {
                "display_name": "Avatar Owner",
                "bio": "Testing invalid upload.",
                "avatar": invalid_avatar,
            }
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.avatar.name,
            old_avatar_name
        )

        self.assertTrue(
            self.profile.avatar.storage.exists(
                old_avatar_name
            )
        )

class ProfileDetailViewTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="profile_owner",
            password="testpassword123"
        )

        self.other_user = User.objects.create_user(
            username="other_user",
            password="testpassword123"
        )

        self.profile = self.owner.profile

        self.profile.display_name = "Aylar"
        self.profile.bio = "I love video games."
        self.profile.save()

        self.review_game = Game.objects.create(
            title="Review Game",
            description="A test game.",
            release_date=date(2020, 1, 1),
            developer="Test Studio",
            publisher="Test Publisher",
            rating=Decimal("9.0")
        )

        self.library_game = Game.objects.create(
            title="Library Only Game",
            description="A library test game.",
            release_date=date(2021, 1, 1),
            developer="Test Studio",
            publisher="Test Publisher",
            rating=Decimal("8.5")
        )

        Review.objects.create(
            game=self.review_game,
            user=self.owner,
            body="A thoughtful review.",
            rating=Decimal("9.0")
        )

        self.owner.games.add(self.library_game)

        self.url = reverse(
            "profile_detail",
            args=["profile_owner"]
        )

    def test_profile_displays_public_information_and_reviews(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "Aylar")
        self.assertContains(response, "@profile_owner")
        self.assertContains(response, "I love video games.")
        self.assertContains(response, "A thoughtful review.")
        self.assertContains(response, "Review Game")

    def test_private_library_is_hidden_from_guest(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "This user's game library is private."
        )

        self.assertNotContains(
            response,
            "Library Only Game"
        )

    def test_owner_can_view_private_library(self):
        self.client.force_login(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Library Only Game"
        )

    def test_other_user_cannot_view_private_library(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertNotContains(
            response,
            "Library Only Game"
        )

    def test_guest_can_view_public_library(self):
        self.profile.is_library_public = True
        self.profile.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Library Only Game"
        )

    def test_other_user_can_view_public_library(self):
        self.profile.is_library_public = True
        self.profile.save()

        self.client.force_login(self.other_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Library Only Game"
        )

    def test_nonexistent_profile_returns_404(self):
        response = self.client.get(
            reverse(
                "profile_detail",
                args=["unknown_user"]
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_profile_url(self):
        self.assertEqual(
            self.url,
            "/profiles/profile_owner/"
        )
    
    def test_library_is_paginated(self):
        self.owner.games.add(
            Game.objects.create(
                title="A Game",
                description="Test",
                release_date=date(2022, 1, 1),
                developer="Studio",
                publisher="Publisher",
                rating=Decimal("8.0")
            ),
            Game.objects.create(
                title="B Game",
                description="Test",
                release_date=date(2022, 1, 1),
                developer="Studio",
                publisher="Publisher",
                rating=Decimal("8.0")
            )
        )

        self.client.force_login(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        library = response.context["library"]

        self.assertEqual(library.paginator.count, 3)
        self.assertEqual(library.paginator.num_pages, 2)
        self.assertEqual(len(library), 2)

    def test_library_second_page(self):
        self.owner.games.add(
            Game.objects.create(
                title="A Game",
                description="Test",
                release_date=date(2022, 1, 1),
                developer="Studio",
                publisher="Publisher",
                rating=Decimal("8.0")
            ),
            Game.objects.create(
                title="B Game",
                description="Test",
                release_date=date(2022, 1, 1),
                developer="Studio",
                publisher="Publisher",
                rating=Decimal("8.0")
            )
        )

        self.client.force_login(self.owner)

        response = self.client.get(
            self.url + "?page=2"
        )

        self.assertEqual(response.status_code, 200)

        library = response.context["library"]

        self.assertEqual(library.number, 2)
        self.assertEqual(len(library), 1)
        self.assertEqual(
            library.object_list[0].title,
            "Library Only Game"
    )

    def test_private_library_has_no_pagination(self):
        response = self.client.get(self.url)

        self.assertIsNone(
            response.context["library"]
        )

        self.assertNotContains(
            response,
            "Page 1 of"
        )

    def test_review_game_title_links_to_game_detail(self):
        response = self.client.get(self.url)

        self.assertContains(
            response,
            reverse(
                "game_detail",
                args=[self.review_game.pk]
            )
        )

    def test_guest_cannot_access_edit_profile(self):
        url = reverse(
            "edit_profile",
            args=["profile_owner"]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_owner_can_update_profile(self):
        self.client.force_login(self.owner)

        url = reverse(
            "edit_profile",
            args=["profile_owner"]
        )

        response = self.client.post(
            url,
            {
                "display_name": "Updated Name",
                "bio": "My updated bio."
            }
        )

        self.assertEqual(response.status_code, 302)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.display_name,
            "Updated Name"
        )

        self.assertEqual(
            self.profile.bio,
            "My updated bio."
        )

    def test_other_user_cannot_access_edit_profile(self):
        self.client.force_login(self.other_user)

        url = reverse(
            "edit_profile",
            args=["profile_owner"]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 403)

    def test_other_user_cannot_update_profile(self):
        self.client.force_login(self.other_user)

        url = reverse(
            "edit_profile",
            args=["profile_owner"]
        )

        response = self.client.post(
            url,
            {
                "display_name": "Hacked Name",
                "bio": "Unauthorized change."
            }
        )

        self.assertEqual(response.status_code, 403)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.display_name,
            "Aylar"
        )

        self.assertEqual(
            self.profile.bio,
            "I love video games."
        )
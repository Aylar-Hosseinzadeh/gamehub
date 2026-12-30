from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST, require_http_methods
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden

from .forms import GameForm, ReviewForm, CommentForm, ProfileForm
from .models import Game, Review, Comment, Profile

def game_list(request):
    search_query = request.GET.get("search")
    rating = request.GET.get("rating")
    sort = request.GET.get("sort")
    page_number = request.GET.get("page")
    params = request.GET.copy()
    params.pop("page", None)

    query_string = params.urlencode()

    games = Game.objects.all()
    if search_query:
        games = games.filter(title__icontains=search_query)

    if rating:
        try:
            rating_value = Decimal(rating)

            if not rating_value.is_finite():
                raise InvalidOperation

            if Decimal("0") <= rating_value <= Decimal("10"):
                games = games.filter(rating__gte=rating_value)
            else:
                messages.warning(
                    request,
                    "Rating filter must be between 0 and 10."
                )
                rating = None

        except InvalidOperation:
            messages.warning(
                request,
                "Please enter a valid rating."
            )
            rating = None

    sort_options = {
        "rating_desc": "-rating",
        "rating_asc": "rating",
        "title_asc": "title",
        "title_desc": "-title",
    }

    if sort in sort_options:
        games = games.order_by(sort_options[sort], "pk")
    else:
        games = games.order_by("pk")

    paginator = Paginator(games, 2)
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "games/game_list.html",
        {
            "games": page_obj,
            "search_query": search_query,
            "rating" : rating,
            "sort" : sort,
            "query_string" : query_string,
        }
    )

def home(request):
    return render(request, "games/home.html")

def profile_detail(request, username):
    profile = get_object_or_404(
        Profile.objects.select_related("user"),
        user__username=username
    )

    is_owner = (
        request.user.is_authenticated
        and request.user.pk == profile.user_id
    )

    can_view_library = (
        is_owner or profile.is_library_public
    )

    reviews = (
        profile.user.game_reviews
        .select_related("game")
        .order_by("-created_at")
    )

    library = None

    if can_view_library:
        library_queryset = profile.user.games.order_by(
            "title", "pk"
        )

        paginator = Paginator(library_queryset, 2)

        library = paginator.get_page(
            request.GET.get("page")
        )

    return render(
        request,
        "games/profile_detail.html",
        {
            "profile": profile,
            "reviews": reviews,
            "library": library,
            "is_owner": is_owner,
            "can_view_library": can_view_library,
        }
    )

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            messages.success(request, "You have logged in successfully.")
            return redirect("game_list")
        messages.error(request, "Invalid username or password.")

    return render(request, "games/login.html")

@require_POST
def logout_view(request):
    logout(request)
    return redirect("game_list")

def get_game_detail_context(request, game, review_form=None):
    reviews = (
    game.reviews
    .select_related("user")
    .prefetch_related("comments__user")
    .order_by("-created_at")
    )

    user_review = None
    in_library = False

    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        in_library = request.user.games.filter(pk=game.pk).exists()

    if review_form is None:
        review_form = ReviewForm()

    for review in reviews:
        review.comment_form = CommentForm()

    return {
        "game": game,
        "in_library": in_library,
        "reviews": reviews,
        "user_review": user_review,
        "review_form": review_form,
    }

def detail(request, pk):
    game = get_object_or_404(Game, pk=pk)

    context = get_game_detail_context(request, game)

    return render(
        request,
        "games/detail.html",
        context
    )

@login_required(login_url="/login/")
@require_POST
def add_review(request, pk):
    game = get_object_or_404(Game, pk=pk)

    if Review.objects.filter(game=game, user=request.user).exists():
        messages.info(
            request,
            "You have already reviewed this game."
        )
        return redirect("game_detail", pk=game.pk)

    form = ReviewForm(request.POST)

    if form.is_valid():
        try:
            with transaction.atomic():
                review = form.save(commit=False)
                review.game = game
                review.user = request.user
                review.save()

        except IntegrityError:
            messages.info(
                request,
                "You have already reviewed this game."
            )

        else:
            messages.success(
                request,
                "Your review has been submitted successfully."
            )

        return redirect("game_detail", pk=game.pk)

    context = get_game_detail_context(
        request,
        game,
        review_form=form
    )

    return render(
        request,
        "games/detail.html",
        context
    )

@login_required(login_url="/login/")
@require_POST
def add_comment(request, pk, review_pk):
    game = get_object_or_404(Game, pk=pk)

    review = get_object_or_404(
        Review,
        pk=review_pk,
        game=game
    )

    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.review = review
        comment.user = request.user
        comment.save()

        messages.success(
            request,
            "Your comment has been submitted successfully."
        )

        return redirect("game_detail", pk=game.pk)

    context = get_game_detail_context(request, game)

    for item in context["reviews"]:
        if item.pk == review.pk:
            item.comment_form = form

    return render(
        request,
        "games/detail.html",
        context
    )

@login_required(login_url="/login/")
@require_http_methods(["GET", "POST"])
def edit_review(request, pk):
    game = get_object_or_404(Game, pk=pk)

    review = get_object_or_404(
        Review,
        game=game,
        user=request.user
    )

    if request.method == "POST":
        form = ReviewForm(
            request.POST,
            instance=review
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Your review has been updated successfully."
            )

            return redirect("game_detail", pk=game.pk)

    else:
        form = ReviewForm(instance=review)

    context = get_game_detail_context(
        request,
        game,
        review_form=form
    )

    context["editing_review"] = True

    return render(
        request,
        "games/detail.html",
        context
    )


@login_required(login_url="/login/")
@require_POST
def delete_review(request, pk):
    game = get_object_or_404(Game, pk=pk)

    review = get_object_or_404(
        Review,
        game=game,
        user=request.user
    )

    review.delete()

    messages.success(
        request,
        "Your review has been deleted successfully."
    )

    return redirect("game_detail", pk=game.pk)

@login_required(login_url="/login/")
@require_POST
def add_to_library(request, pk):
    game = get_object_or_404(Game, pk=pk)

    game.users.add(request.user)
    messages.success(request, "Game added to your library.")

    return redirect("game_detail", pk=game.pk)


@login_required(login_url="/login/")
@require_POST
def remove_from_library(request, pk):
    game = get_object_or_404(Game, pk=pk)

    game.users.remove(request.user)
    messages.success(request, "Game removed from your library.")

    return redirect("game_detail", pk=game.pk)

@staff_member_required(login_url="/login/")
def add_game(request):
    if request.method == "POST":
        form = GameForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("game_list")

    else:
        form = GameForm()

    return render(request, "games/add_game.html", {"form": form})


@login_required(login_url="/login/")
@require_http_methods(["GET", "POST"])
def edit_comment(request, pk, review_pk, comment_pk):
    game = get_object_or_404(Game, pk=pk)

    comment = get_object_or_404(
        Comment,
        pk=comment_pk,
        review__pk=review_pk,
        review__game=game,
        user=request.user
    )

    if request.method == "POST":
        form = CommentForm(
            request.POST,
            instance=comment
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Your comment has been updated successfully."
            )

            return redirect("game_detail", pk=game.pk)

    else:
        form = CommentForm(instance=comment)

    return render(
        request,
        "games/edit_comment.html",
        {
            "game": game,
            "comment": comment,
            "form": form,
        }
    )

@login_required(login_url="/login/")
@require_POST
def delete_comment(request, pk, review_pk, comment_pk):
    game = get_object_or_404(Game, pk=pk)

    comment = get_object_or_404(
        Comment,
        pk=comment_pk,
        review__pk=review_pk,
        review__game=game,
        user=request.user
    )

    comment.delete()

    messages.success(
        request,
        "Your comment has been deleted successfully."
    )

    return redirect("game_detail", pk=game.pk)

@login_required
def edit_profile(request, username):
    profile = get_object_or_404(
        Profile,
        user__username=username
    )

    if request.user.pk != profile.user_id:
        return HttpResponseForbidden(
            "You are not allowed to edit this profile."
        )

    if request.method == "POST":
        old_avatar_name = profile.avatar.name if profile.avatar else None

        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():
            updated_profile = form.save()

            new_avatar_name = (
                updated_profile.avatar.name
                if updated_profile.avatar
                else None
            )

            if (
                old_avatar_name
                and old_avatar_name != new_avatar_name
            ):
                profile.avatar.storage.delete(old_avatar_name)

            messages.success(
                request,
                "Your profile has been updated successfully."
            )

            return redirect(
                "profile_detail",
                username=profile.user.username
            )

    else:
        form = ProfileForm(instance=profile)

    return render(
        request,
        "games/edit_profile.html",
        {
            "form": form,
            "profile": profile,
        }
    )
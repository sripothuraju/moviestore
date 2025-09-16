from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .forms import RegistrationForm, ReviewForm
from .models import Movie, Review, Cart, CartItem, Order, OrderItem

def home(request):
    return render(request, "store/home.html")

def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Registration successful. You are now logged in.")
            login(request, user)
            return redirect("movie_list")
    else:
        form = RegistrationForm()
    return render(request, "registration/register.html", {"form": form})

def movie_list(request):
    q = request.GET.get("q", "")
    movies = Movie.objects.all()
    if q:
        movies = movies.filter(title__icontains=q)
    return render(request, "store/movie_list.html", {"movies": movies, "q": q})

def movie_detail(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    reviews = movie.reviews.select_related("user")
    return render(request, "store/movie_detail.html", {"movie": movie, "reviews": reviews})

@login_required
def review_create(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.movie = movie
            review.save()
            messages.success(request, "Review added.")
            return redirect("movie_detail", pk=movie.pk)
    else:
        form = ReviewForm()
    return render(request, "store/review_form.html", {"form": form, "movie": movie})

@login_required
def review_edit(request, pk):
    review = get_object_or_404(Review, pk=pk)
    if review.user != request.user:
        return HttpResponseForbidden("You can only edit your own reviews.")
    if request.method == "POST":
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, "Review updated.")
            return redirect("movie_detail", pk=review.movie.pk)
    else:
        form = ReviewForm(instance=review)
    return render(request, "store/review_form.html", {"form": form, "movie": review.movie})

@login_required
def review_delete(request, pk):
    review = get_object_or_404(Review, pk=pk)
    if review.user != request.user:
        return HttpResponseForbidden("You can only delete your own reviews.")
    movie_pk = review.movie.pk
    if request.method == "POST":
        review.delete()
        messages.success(request, "Review deleted.")
        return redirect("movie_detail", pk=movie_pk)
    return render(request, "store/review_confirm_delete.html", {"review": review})

def _get_or_create_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart

@login_required
def cart_detail(request):
    cart = _get_or_create_cart(request.user)
    items = cart.items.select_related("movie")
    subtotal = sum(i.movie.price * i.quantity for i in items)
    return render(request, "store/cart_detail.html", {"cart": cart, "items": items, "subtotal": subtotal})

@login_required
def cart_add(request, movie_id):
    movie = get_object_or_404(Movie, pk=movie_id)
    cart = _get_or_create_cart(request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, movie=movie)
    if not created:
        item.quantity += 1
        item.save()
    messages.success(request, f"Added {movie.title} to cart.")
    return redirect("movie_detail", pk=movie_id)

@login_required
def cart_remove(request, item_id):
    cart = _get_or_create_cart(request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    item.delete()
    messages.info(request, "Item removed from cart.")
    return redirect("cart_detail")

@login_required
def order_create(request):
    cart = _get_or_create_cart(request.user)
    items = list(cart.items.select_related("movie"))
    if not items:
        messages.warning(request, "Your cart is empty.")
        return redirect("cart_detail")
    total = sum(Decimal(i.movie.price) * i.quantity for i in items)
    order = Order.objects.create(user=request.user, total=total)
    for i in items:
        OrderItem.objects.create(
            order=order, movie=i.movie, quantity=i.quantity, price_at_purchase=i.movie.price
        )
    cart.items.all().delete()
    messages.success(request, "Order placed!")
    return redirect("order_list")

@login_required
def order_list(request):
    orders = request.user.orders.prefetch_related("items__movie").order_by("-created_at")
    return render(request, "store/order_list.html", {"orders": orders})

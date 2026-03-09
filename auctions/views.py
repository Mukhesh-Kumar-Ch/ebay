from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.utils import timezone

from .models import User, AuctionListing, Watchlist, Bid, Comment
from .forms import CreateListingForm, BidForm, CommentForm


def index(request):
    active_listings = AuctionListing.objects.filter(is_active=True)
    
    # Add current price to each listing
    for listing in active_listings:
        highest_bid = listing.bids.all().first()
        listing.current_price = highest_bid.amount if highest_bid else listing.starting_bid
    
    return render(request, "auctions/index.html", {
        "listings": active_listings
    })


def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "auctions/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "auctions/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "auctions/register.html")


@login_required(login_url='login')
def create_listing(request):
    if request.method == "POST":
        form = CreateListingForm(request.POST)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.created_by = request.user
            listing.save()
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "auctions/create_listing.html", {
                "form": form
            })
    else:
        form = CreateListingForm()
        return render(request, "auctions/create_listing.html", {
            "form": form
        })


def listing_detail(request, listing_id):
    listing = get_object_or_404(AuctionListing, pk=listing_id)
    
    # Calculate current price
    highest_bid = listing.bids.all().first()
    current_price = highest_bid.amount if highest_bid else listing.starting_bid
    
    error_message = None
    success_message = None
    is_watchlisted = False
    is_winner = False
    bid_form = None
    comment_form = None
    
    # Check if user has watchlisted this item
    if request.user.is_authenticated:
        try:
            watchlist = request.user.watchlist
            is_watchlisted = listing in watchlist.listings.all()
        except Watchlist.DoesNotExist:
            pass
        
        # Check if user is the winner
        if not listing.is_active and highest_bid and highest_bid.user == request.user:
            is_winner = True
    
    # Handle POST requests
    if request.method == "POST" and request.user.is_authenticated:
        action = request.POST.get('action')
        
        # Handle watchlist toggle
        if action == 'toggle_watchlist':
            try:
                watchlist = request.user.watchlist
            except Watchlist.DoesNotExist:
                watchlist = Watchlist.objects.create(user=request.user)
            
            if listing in watchlist.listings.all():
                watchlist.listings.remove(listing)
                success_message = "Removed from watchlist"
            else:
                watchlist.listings.add(listing)
                success_message = "Added to watchlist"
                is_watchlisted = not is_watchlisted
            
            return HttpResponseRedirect(reverse("listing_detail", args=[listing_id]))
        
        # Handle bid
        elif action == 'place_bid':
            bid_form = BidForm(request.POST)
            if bid_form.is_valid():
                bid_amount = bid_form.cleaned_data['amount']
                
                # Validation
                if bid_amount < listing.starting_bid:
                    error_message = f"Bid must be at least ${listing.starting_bid}"
                elif highest_bid and bid_amount <= highest_bid.amount:
                    error_message = f"Bid must be greater than the current price of ${current_price}"
                else:
                    # Create the bid
                    bid = bid_form.save(commit=False)
                    bid.listing = listing
                    bid.user = request.user
                    bid.save()
                    success_message = f"Bid of ${bid_amount} placed successfully!"
                    return HttpResponseRedirect(reverse("listing_detail", args=[listing_id]))
        
        # Handle close auction
        elif action == 'close_auction':
            if listing.created_by == request.user and listing.is_active:
                listing.is_active = False
                listing.closed_at = timezone.now()
                listing.save()
                success_message = "Auction closed"
                return HttpResponseRedirect(reverse("listing_detail", args=[listing_id]))
        
        # Handle comment
        elif action == 'add_comment':
            comment_form = CommentForm(request.POST)
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.listing = listing
                comment.user = request.user
                comment.save()
                success_message = "Comment added"
                return HttpResponseRedirect(reverse("listing_detail", args=[listing_id]))
    
    # Prepare forms for GET request
    if request.user.is_authenticated:
        bid_form = BidForm()
        comment_form = CommentForm()
    
    context = {
        'listing': listing,
        'current_price': current_price,
        'is_watchlisted': is_watchlisted,
        'is_winner': is_winner,
        'is_creator': listing.created_by == request.user,
        'highest_bidder': highest_bid.user if highest_bid else None,
        'bid_form': bid_form,
        'comment_form': comment_form,
        'comments': listing.comments.all(),
        'error_message': error_message,
        'success_message': success_message,
    }
    
    return render(request, "auctions/listing_detail.html", context)


@login_required(login_url='login')
def watchlist(request):
    try:
        user_watchlist = request.user.watchlist
        watchlist_listings = user_watchlist.listings.all()
    except Watchlist.DoesNotExist:
        watchlist_listings = []
    
    # Add current price to each listing
    for listing in watchlist_listings:
        highest_bid = listing.bids.all().first()
        listing.current_price = highest_bid.amount if highest_bid else listing.starting_bid
    
    return render(request, "auctions/watchlist.html", {
        "listings": watchlist_listings
    })


def categories(request):
    # Get all unique categories from active listings
    categories_list = AuctionListing.objects.filter(
        is_active=True, 
        category__isnull=False
    ).exclude(category='').values_list('category', flat=True).distinct().order_by('category')
    
    return render(request, "auctions/categories.html", {
        "categories": categories_list
    })


def category_listings(request, category_name):
    # Get all active listings for the specified category
    listings = AuctionListing.objects.filter(is_active=True, category=category_name)
    
    # Add current price to each listing
    for listing in listings:
        highest_bid = listing.bids.all().first()
        listing.current_price = highest_bid.amount if highest_bid else listing.starting_bid
    
    return render(request, "auctions/category_listings.html", {
        "category": category_name,
        "listings": listings
    })





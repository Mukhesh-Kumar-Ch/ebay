from django.contrib import admin
from .models import AuctionListing, Bid, Comment, Watchlist


@admin.register(AuctionListing)
class AuctionListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_by', 'category', 'starting_bid', 'is_active', 'created_at')
    list_filter = ('is_active', 'category', 'created_at')
    search_fields = ('title', 'description', 'category')
    readonly_fields = ('created_at', 'updated_at', 'closed_at')
    fieldsets = (
        ('Listing Information', {
            'fields': ('title', 'description', 'category', 'image_url')
        }),
        ('Pricing', {
            'fields': ('starting_bid',)
        }),
        ('Creator', {
            'fields': ('created_by',)
        }),
        ('Status', {
            'fields': ('is_active', 'closed_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ('user', 'listing', 'amount', 'created_at')
    list_filter = ('created_at', 'amount')
    search_fields = ('user__username', 'listing__title')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Bid Information', {
            'fields': ('listing', 'user', 'amount')
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'listing', 'created_at', 'text_preview')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'listing__title', 'text')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Comment Information', {
            'fields': ('listing', 'user', 'text')
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def text_preview(self, obj):
        return obj.text[:100] + '...' if len(obj.text) > 100 else obj.text
    text_preview.short_description = 'Comment'


@admin.register(Watchlist)
class WatchlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'listing_count')
    search_fields = ('user__username',)
    filter_horizontal = ('listings',)
    
    def listing_count(self, obj):
        return obj.listings.count()
    listing_count.short_description = 'Number of Listings'


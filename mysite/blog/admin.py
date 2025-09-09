from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Post, Comment, Tag

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'created_at')
    prepopulated_fields = {'slug': ('title',)}

admin.site.register(Comment)
admin.site.register(Tag)

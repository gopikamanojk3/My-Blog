from django import forms
from .models import Post, Comment, Tag

class PostForm(forms.ModelForm):
    tags_field = forms.CharField(required=False,
                                 help_text="Comma-separated tags (e.g. django,python)")

    class Meta:
        model = Post
        fields = ['title', 'content']

    def save(self, commit=True, author=None):
        instance = super().save(commit=False)
        if author:
            instance.author = author
        if commit:
            instance.save()
            tags_raw = self.cleaned_data.get('tags_field', '')
            tags = [t.strip() for t in tags_raw.split(',') if t.strip()]
            # attach tags
            for tag_name in tags:
                tag_obj, created = Tag.objects.get_or_create(name=tag_name)
                instance.tags.add(tag_obj)
        return instance

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'rows':3, 'placeholder':'Add a comment...'})
        }

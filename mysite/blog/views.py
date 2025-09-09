from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .models import Post, Comment, Tag
from .forms import PostForm, CommentForm
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.db.models import Q
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('blog:post_list')
    else:
        form = UserCreationForm()
    return render(request, 'blog/signup.html', {'form': form})

@require_POST
def custom_logout(request):
    logout(request)
    return redirect('blog:post_list')   # or redirect('/')


class PostListView(ListView):
    model = Post
    template_name = "blog/post_list.html"  
    context_object_name = "posts"

    paginate_by = 6

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '')
        tag = self.request.GET.get('tag', '')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q) | Q(author__username__icontains=q)).distinct()
        if tag:
            qs = qs.filter(tags__name=tag)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['tags'] = Tag.objects.all()
        return ctx
    def post_list(request):
        posts = Post.objects.all()
        tag_name = request.GET.get("tag")
        if tag_name:
            posts = posts.filter(tags__name=tag_name)

        tags = Tag.objects.all()

        return render(request, "blog/post_list.html", {
            "posts": posts,
            "tags": tags,
        })


class PostDetailView(DetailView):
    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['comment_form'] = CommentForm()
        ctx['comments'] = self.object.comments.filter(active=True)
        ctx['liked'] = False
        user = self.request.user
        if user.is_authenticated and user in self.object.likes.all():
            ctx['liked'] = True
        return ctx

class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'

    def form_valid(self, form):
        # save with author
        form.instance.author = self.request.user
        response = super().form_valid(form)
        # if tags were supplied they are handled in form.save override when commit
        tags_raw = form.cleaned_data.get('tags_field', '')
        tags = [t.strip() for t in tags_raw.split(',') if t.strip()]
        for tag_name in tags:
            tag_obj, _ = Tag.objects.get_or_create(name=tag_name)
            self.object.tags.add(tag_obj)
        return response

class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_initial(self):
        initial = super().get_initial()
        initial['tags_field'] = ','.join([t.name for t in self.object.tags.all()])
        return initial

    def form_valid(self, form):
        # clear tags and re-add to replace with updated ones
        self.object.tags.clear()
        response = super().form_valid(form)
        tags_raw = form.cleaned_data.get('tags_field', '')
        tags = [t.strip() for t in tags_raw.split(',') if t.strip()]
        for tag_name in tags:
            tag_obj,_ = Tag.objects.get_or_create(name=tag_name)
            self.object.tags.add(tag_obj)
        return response

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('blog:post_list')
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

@login_required
def add_comment(request, slug):
    post = get_object_or_404(Post, slug=slug)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            comment.save()
    return redirect(post.get_absolute_url())

@login_required
def toggle_like(request, slug):
    post = get_object_or_404(Post, slug=slug)
    user = request.user
    if user in post.likes.all():
        post.likes.remove(user)
    else:
        post.likes.add(user)
    return redirect(post.get_absolute_url())

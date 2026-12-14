from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, UpdateView

from core.constants import COMMENTS_BY_PAGE
from .forms import CommentForm, PostForm, UserUpdateForm
from .mixins import CommentMixin, OnlyAuthorMixin, PostMixin
from .models import Category, Post
from .services import (
    annotate_posts,
    filter_published_posts,
    get_post_for_user,
    paginate_queryset,
)

User = get_user_model()


def index(request):
    post_list = annotate_posts(filter_published_posts(Post.objects.all()))
    return render(request, 'blog/index.html', {
        'page_obj': paginate_queryset(request, post_list),
    })


def post_detail(request, post_id):
    post = get_post_for_user(request, post_id)
    comments = post.comments.select_related('author')
    return render(request, 'blog/detail.html', {
        'post': post,
        'page_obj': paginate_queryset(request, comments, COMMENTS_BY_PAGE),
        'form': CommentForm(),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    post_list = annotate_posts(filter_published_posts(category.posts.all()))
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate_queryset(request, post_list),
    })


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    post_list = annotate_posts(profile_user.posts.all())
    if profile_user != request.user:
        post_list = filter_published_posts(post_list)
    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate_queryset(request, post_list),
    })


@login_required
def edit_profile(request):
    form = UserUpdateForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


class PostUpdateView(PostMixin, UpdateView):
    form_class = PostForm

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={self.pk_url_kwarg: self.kwargs[self.pk_url_kwarg]},
        )


class PostDeleteView(PostMixin, DeleteView):
    pass


class CommentCreateView(CommentMixin, CreateView):
    form_class = CommentForm

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.post = get_post_for_user(
            self.request, self.kwargs['post_id']
        )
        return super().form_valid(form)


class CommentUpdateView(CommentMixin, OnlyAuthorMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, OnlyAuthorMixin, DeleteView):
    pass

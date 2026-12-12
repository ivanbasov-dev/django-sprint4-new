from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timezone import now
from django.views.decorators.http import require_POST
from django.views.generic import DeleteView, UpdateView

from core.constants import POSTS_BY_PAGE

from .forms import CommentForm, PostForm, UserUpdateForm
from .models import Category, Comment, Post

User = get_user_model()


def annotate_posts(queryset):
    """Подгрузить связанные объекты и посчитать комментарии."""
    return queryset.select_related(
        'author', 'category', 'location'
    ).annotate(
        comment_count=Count('comments')
    ).order_by(*Post._meta.ordering)


def filter_published_posts(queryset):
    """Оставить только доступные для показа публикации."""
    return queryset.filter(
        is_published=True,
        category__is_published=True,
        pub_date__lte=now(),
    )


def get_post_for_user(request, post_id):
    """Получить публикацию: скрытые публикации видит только их автор."""
    post = get_object_or_404(
        Post.objects.select_related('author', 'category', 'location'),
        pk=post_id,
    )
    if post.author != request.user:
        post = get_object_or_404(
            filter_published_posts(Post.objects.all()),
            pk=post_id,
        )
    return post


def paginate_posts(request, queryset):
    """Получить нужную страницу из списка публикаций."""
    paginator = Paginator(queryset, POSTS_BY_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    post_list = annotate_posts(filter_published_posts(Post.objects.all()))
    return render(request, 'blog/index.html', {
        'page_obj': paginate_posts(request, post_list),
    })


def post_detail(request, post_id):
    post = get_post_for_user(request, post_id)
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.select_related('author'),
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
        'page_obj': paginate_posts(request, post_list),
    })


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    post_list = profile_user.posts.all()
    if profile_user != request.user:
        post_list = filter_published_posts(post_list)
    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate_posts(request, annotate_posts(post_list)),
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


class OnlyAuthorMixin(UserPassesTestMixin):
    """Пускает только автора объекта, остальных ведёт на страницу поста."""

    def test_func(self):
        return self.get_object().author == self.request.user

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect(
                'blog:post_detail', post_id=self.kwargs['post_id']
            )
        return super().handle_no_permission()


class PostMixin(OnlyAuthorMixin):
    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'


class PostUpdateView(PostMixin, UpdateView):
    form_class = PostForm

    def get_success_url(self):
        return reverse('blog:post_detail', kwargs={'post_id': self.object.pk})


class PostDeleteView(PostMixin, DeleteView):

    def get_context_data(self, **kwargs):
        kwargs['form'] = PostForm(instance=self.object)
        return super().get_context_data(**kwargs)

    def get_success_url(self):
        return reverse(
            'blog:profile', kwargs={'username': self.request.user.username}
        )


class CommentMixin(OnlyAuthorMixin):
    model = Comment
    template_name = 'blog/comment.html'
    pk_url_kwarg = 'comment_id'

    def get_object(self, queryset=None):
        return get_object_or_404(
            Comment,
            pk=self.kwargs['comment_id'],
            post=get_post_for_user(self.request, self.kwargs['post_id']),
        )

    def get_success_url(self):
        return reverse(
            'blog:post_detail', kwargs={'post_id': self.kwargs['post_id']}
        )


class CommentUpdateView(CommentMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    pass


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_post_for_user(request, post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.select_related('author'),
        'form': form,
    })

from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils.timezone import now

from core.constants import POSTS_BY_PAGE
from .models import Post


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


def paginate_queryset(request, queryset, per_page=POSTS_BY_PAGE):
    """Получить нужную страницу из списка объектов."""
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get('page'))

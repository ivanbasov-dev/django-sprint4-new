from django.contrib.auth import get_user_model
from django.db import models

from core.constants import CHAR_FIELD_MAX_LENGTH, STR_LENGTH_LIMIT

User = get_user_model()


class CreatedAtAbstract(models.Model):
    """Абстрактная модель. Добавляет время создания."""

    created_at = models.DateTimeField(
        'Добавлено',
        auto_now_add=True,
    )

    class Meta:
        abstract = True
        ordering = ('created_at',)


class IsPublishedCreatedAtAbstract(CreatedAtAbstract):
    """Абстрактная модель. Добавляет флаг публикации и время создания."""

    is_published = models.BooleanField(
        'Опубликовано',
        default=True,
        help_text='Снимите галочку, чтобы скрыть публикацию.',
    )

    class Meta(CreatedAtAbstract.Meta):
        abstract = True


class Category(IsPublishedCreatedAtAbstract):
    title = models.CharField(
        'Заголовок',
        max_length=CHAR_FIELD_MAX_LENGTH,
    )
    description = models.TextField('Описание')
    slug = models.SlugField(
        'Идентификатор',
        unique=True,
        help_text=(
            'Идентификатор страницы для URL; разрешены символы латиницы, '
            'цифры, дефис и подчёркивание.'
        ),
    )

    class Meta(IsPublishedCreatedAtAbstract.Meta):
        verbose_name = 'категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.title[:STR_LENGTH_LIMIT]


class Location(IsPublishedCreatedAtAbstract):
    name = models.CharField(
        'Название места',
        max_length=CHAR_FIELD_MAX_LENGTH,
    )

    class Meta(IsPublishedCreatedAtAbstract.Meta):
        verbose_name = 'местоположение'
        verbose_name_plural = 'Местоположения'

    def __str__(self):
        return self.name[:STR_LENGTH_LIMIT]


class Post(IsPublishedCreatedAtAbstract):
    title = models.CharField(
        'Заголовок',
        max_length=CHAR_FIELD_MAX_LENGTH,
    )
    text = models.TextField('Текст')
    pub_date = models.DateTimeField(
        'Дата и время публикации',
        help_text=(
            'Если установить дату и время в будущем — '
            'можно делать отложенные публикации.'
        ),
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Автор публикации',
    )
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Местоположение',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Категория',
    )
    image = models.ImageField(
        'Изображение',
        upload_to='post_images/',
        blank=True,
        null=True,
    )

    class Meta:
        default_related_name = 'posts'
        ordering = ('-pub_date',)
        verbose_name = 'публикация'
        verbose_name_plural = 'Публикации'

    def __str__(self):
        return self.title[:STR_LENGTH_LIMIT]


class Comment(CreatedAtAbstract):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        verbose_name='Публикация',
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Автор комментария',
    )
    text = models.TextField('Текст комментария')

    class Meta(CreatedAtAbstract.Meta):
        default_related_name = 'comments'
        verbose_name = 'комментарий'
        verbose_name_plural = 'Комментарии'

    def __str__(self):
        return self.text[:STR_LENGTH_LIMIT]

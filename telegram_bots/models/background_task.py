from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from django_stubs_ext.db.models import TypedModelMeta

from ..enums import BackgroundTaskStatus
from ..models.chat import Chat
from .base import AbstractBlock

from typing import TYPE_CHECKING


class BackgroundTask(AbstractBlock):
    telegram_bot = models.ForeignKey(
        'TelegramBot',
        on_delete=models.CASCADE,
        related_name='background_tasks',
        verbose_name=_('Telegram бот'),
    )
    status = models.CharField(
        _('Статус'),
        max_length=7,
        choices=BackgroundTaskStatus,
        default=BackgroundTaskStatus.PENDING,
    )
    interval = models.PositiveIntegerField(
        _('Интервал'),
        validators=[
            MinValueValidator(settings.TELEGRAM_BOT_MIN_BACKGROUND_TASK_INTERVAL),
            MaxValueValidator(settings.TELEGRAM_BOT_MAX_BACKGROUND_TASK_INTERVAL),
        ],
    )
    last_completed_date = models.DateTimeField(
        _('Дата последнего выполнения'), blank=True, null=True
    )
    target_connections = None

    if TYPE_CHECKING:
        results: models.Manager[BackgroundTaskResult]

    class Meta(TypedModelMeta):
        db_table = 'telegram_bot_background_task'
        verbose_name = _('Фоновая задача')
        verbose_name_plural = _('Фоновые задачи')

    def __str__(self) -> str:
        return self.name


class BackgroundTaskResult(models.Model):
    task = models.ForeignKey(
        'BackgroundTask',
        on_delete=models.CASCADE,
        related_name='results',
        verbose_name=_('Фоновая задача'),
    )
    chats = models.ManyToManyField(
        Chat, related_name='background_task_results', verbose_name=_('Чаты')
    )
    completed_date = models.DateTimeField(_('Дата выполнения'))

    class Meta(TypedModelMeta):
        db_table = 'telegram_bot_background_task_result'
        verbose_name = _('Результат фоновой задачи')
        verbose_name_plural = _('Результаты фоновых задач')

    def __str__(self) -> str:
        return f'ID: {self.id} | Task ID: {self.task_id}'

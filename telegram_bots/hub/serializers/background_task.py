from django.db import transaction
from django.utils.functional import cached_property

from rest_framework import fields, serializers

from ...models import BackgroundTask, BackgroundTaskResult
from ...serializers.mixins import TelegramBotMixin
from .connection import ConnectionSerializer

from typing import Any


class BackgroundTaskListSerializer(serializers.ListSerializer[list[BackgroundTask]]):
    def run_validation(self, data: Any = fields.empty) -> dict[str, Any]:
        return self.run_child_validation(data)

    def update(
        self, tasks: list[BackgroundTask], validated_data: dict[str, Any]
    ) -> list[BackgroundTask]:
        status: str | None = validated_data.get('status')

        for task in tasks:
            task.status = status or task.status

        BackgroundTask.objects.bulk_update(tasks, fields=['status'])
        return tasks

    def save(self, **kwargs: Any) -> list[BackgroundTask]:
        if self.instance is None:
            raise NotImplementedError("Bulk creation isn't implemented.")

        self.instance = self.update(self.instance, self.validated_data)
        return self.instance


class BackgroundTaskSerializer(serializers.ModelSerializer[BackgroundTask]):
    source_connections = ConnectionSerializer(many=True)

    class Meta:
        model = BackgroundTask
        fields = [
            'id',
            'status',
            'interval',
            'last_completed_date',
            'source_connections',
        ]
        read_only_fields = ['interval', 'last_completed_date', 'source_connections']
        list_serializer_class = BackgroundTaskListSerializer

    def update(
        self, task: BackgroundTask, validated_data: dict[str, Any]
    ) -> BackgroundTask:
        task.status = validated_data.get('status', task.status)
        task.save(update_fields=['status'])
        return task


class BackgroundTaskResultSerializer(
    TelegramBotMixin, serializers.ModelSerializer[BackgroundTaskResult]
):
    chat_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True)

    class Meta:
        model = BackgroundTaskResult
        fields = ['id', 'chat_ids', 'completed_date']

    @cached_property
    def task(self) -> BackgroundTask:
        return self.context['task']

    def create(self, validated_data: dict[str, Any]) -> BackgroundTaskResult:
        chat_ids: list[int] = validated_data.pop('chat_ids')

        with transaction.atomic():
            task: BackgroundTask = self.task
            task_result: BackgroundTaskResult = task.results.create(**validated_data)
            task_result.chats.add(*self.telegram_bot.chats.filter(id__in=chat_ids))

            task.results.exclude(
                id__in=task.results.order_by('-id').values('id')[:10]
            ).delete()

            task.last_completed_date = task_result.completed_date
            task.save(update_fields=['last_completed_date'])

        return task_result

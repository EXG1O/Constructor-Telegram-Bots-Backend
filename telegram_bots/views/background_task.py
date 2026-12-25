from django.db.models import Count, QuerySet

from rest_framework.decorators import action
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin, UpdateModelMixin
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet, ReadOnlyModelViewSet

from drf_spectacular.utils import extend_schema

from constructor_telegram_bots.mixins import IDLookupMixin
from constructor_telegram_bots.permissions import ReadOnly
from users.authentication import JWTAuthentication
from users.permissions import IsTermsAccepted

from ..models import BackgroundTask, BackgroundTaskResult
from ..serializers import (
    BackgroundTaskResultSerializer,
    BackgroundTaskSerializer,
    ChatSerializer,
    DiagramBackgroundTaskSerializer,
)
from .mixins import TelegramBotMixin

from http import HTTPMethod


class BackgroundTaskViewSet(
    IDLookupMixin, TelegramBotMixin, ModelViewSet[BackgroundTask]
):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated & (IsTermsAccepted | ReadOnly)]
    serializer_class = BackgroundTaskSerializer

    def get_queryset(self) -> QuerySet[BackgroundTask]:
        return self.telegram_bot.background_tasks.all()


class DiagramBackgroundTaskViewSet(
    IDLookupMixin,
    TelegramBotMixin,
    ListModelMixin,
    RetrieveModelMixin,
    UpdateModelMixin,
    GenericViewSet[BackgroundTask],
):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated & (IsTermsAccepted | ReadOnly)]
    serializer_class = DiagramBackgroundTaskSerializer

    def get_queryset(self) -> QuerySet[BackgroundTask]:
        background_tasks: QuerySet[BackgroundTask] = (
            self.telegram_bot.background_tasks.all()
        )

        if self.action in ['list', 'retrieve']:
            return background_tasks.prefetch_related('source_connections')

        return background_tasks


class BackgroundTaskResultViewSet(
    IDLookupMixin,
    TelegramBotMixin,
    ReadOnlyModelViewSet[BackgroundTaskResult],
):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated & (IsTermsAccepted | ReadOnly)]
    serializer_class = BackgroundTaskResultSerializer

    def get_queryset(self) -> QuerySet[BackgroundTaskResult]:
        task_results: QuerySet[BackgroundTaskResult] = (
            BackgroundTaskResult.objects.filter(
                task__telegram_bot=self.telegram_bot,
                task_id=self.kwargs['task_id'],
            )
        )

        if self.action in ['list', 'retrieve']:
            return task_results.annotate(chat_count=Count('chats'))

        return task_results

    @extend_schema(responses=ChatSerializer(many=True))
    @action(detail=True, methods=[HTTPMethod.GET])
    def chats(
        self, request: Request, telegram_bot_id: int, task_id: int, id: int
    ) -> Response:
        return Response(ChatSerializer(self.get_object().chats.all(), many=True).data)

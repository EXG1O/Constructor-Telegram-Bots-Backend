from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from constructor_telegram_bots.utils.tests import assert_view_basic_protected
from users.tests.mixins import UserMixin

from ...models import BackgroundTaskResult
from ...tests.mixins import BackgroundTaskMixin, BotChatMixin, TelegramBotMixin
from ..views import BackgroundTaskResultViewSet, BackgroundTaskViewSet
from .mixins import HubMixin

from datetime import datetime
from typing import TYPE_CHECKING, Any


class BackgroundTaskViewSetTestCase(
    BackgroundTaskMixin, HubMixin, TelegramBotMixin, UserMixin, TestCase
):
    def setUp(self) -> None:
        super().setUp()

        self.factory = APIRequestFactory()

        self.list_true_url: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-list',
            kwargs={'telegram_bot_id': self.telegram_bot.id},
        )
        self.list_false_url: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-list',
            kwargs={'telegram_bot_id': 0},
        )
        self.detail_true_url: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-detail',
            kwargs={
                'telegram_bot_id': self.telegram_bot.id,
                'id': self.background_task.id,
            },
        )
        self.detail_false_url_1: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-detail',
            kwargs={'telegram_bot_id': 0, 'id': self.background_task.id},
        )
        self.detail_false_url_2: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-detail',
            kwargs={'telegram_bot_id': self.telegram_bot.id, 'id': 0},
        )

    def test_list(self) -> None:
        view = BackgroundTaskViewSet.as_view({'get': 'list'})

        if TYPE_CHECKING:
            request: Request
            response: Response

        request = self.factory.get(self.list_true_url)
        assert_view_basic_protected(
            view, request, self.hub.service_token, telegram_bot_id=self.telegram_bot.id
        )

        request = self.factory.get(self.list_false_url)
        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        response = view(request, telegram_bot_id=0)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        request = self.factory.get(self.list_true_url)
        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        response = view(request, telegram_bot_id=self.telegram_bot.id)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve(self) -> None:
        view = BackgroundTaskViewSet.as_view({'get': 'retrieve'})

        if TYPE_CHECKING:
            request: Request
            response: Response

        request = self.factory.get(self.detail_true_url)
        assert_view_basic_protected(
            view,
            request,
            self.hub.service_token,
            telegram_bot_id=self.telegram_bot.id,
            id=self.background_task.id,
        )

        for url in [self.detail_false_url_1, self.detail_false_url_2]:
            request = self.factory.get(url)
            force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

            response = view(request, telegram_bot_id=0, id=self.background_task.id)
            self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        request = self.factory.get(self.detail_true_url)
        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        response = view(
            request, telegram_bot_id=self.telegram_bot.id, id=self.background_task.id
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class BackgroundTaskResultViewSetTestCase(
    BackgroundTaskMixin, BotChatMixin, HubMixin, TelegramBotMixin, UserMixin, TestCase
):
    def setUp(self) -> None:
        super().setUp()

        self.factory = APIRequestFactory()

        self.current_datetime: datetime = timezone.now()

        self.task_result: BackgroundTaskResult = self.background_task.results.create(
            completed_date=self.current_datetime
        )

        self.list_url_kwargs: dict[str, Any] = {
            'telegram_bot_id': self.telegram_bot.id,
            'task_id': self.background_task.id,
        }
        self.detail_url_kwargs: dict[str, Any] = {
            **self.list_url_kwargs,
            'id': self.task_result.id,
        }

        self.list_url: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-result-list',
            kwargs=self.list_url_kwargs,
        )
        self.detail_url: str = reverse(
            'api:telegram-bots-hub:telegram-bot-background-task-result-detail',
            kwargs=self.detail_url_kwargs,
        )

    def test_invalid_telegram_bot_id(self) -> None:
        view = BackgroundTaskResultViewSet.as_view({'get': 'list'})

        request: Request = self.factory.get(self.list_url)
        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        view_kwargs: dict[str, Any] = self.list_url_kwargs.copy()
        view_kwargs['telegram_bot_id'] = 0

        response: Response = view(request, **view_kwargs)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_invalid_task_id(self) -> None:
        view = BackgroundTaskResultViewSet.as_view({'get': 'list'})

        request: Request = self.factory.get(self.list_url)
        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        view_kwargs: dict[str, Any] = self.list_url_kwargs.copy()
        view_kwargs['task_id'] = 0

        response: Response = view(request, **view_kwargs)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_invalid_id(self) -> None:
        view = BackgroundTaskResultViewSet.as_view({'get': 'retrieve'})

        request: Request = self.factory.get(self.detail_url)
        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        view_kwargs: dict[str, Any] = self.detail_url_kwargs.copy()
        view_kwargs['id'] = 0

        response: Response = view(request, **view_kwargs)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_list(self) -> None:
        view = BackgroundTaskResultViewSet.as_view({'get': 'list'})

        request: Request = self.factory.get(self.list_url)
        assert_view_basic_protected(
            view, request, self.hub.service_token, **self.list_url_kwargs
        )

        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        response: Response = view(request, **self.list_url_kwargs)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve(self) -> None:
        view = BackgroundTaskResultViewSet.as_view({'get': 'retrieve'})

        request: Request = self.factory.get(self.detail_url)
        assert_view_basic_protected(
            view, request, self.hub.service_token, **self.detail_url_kwargs
        )

        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        response: Response = view(request, **self.detail_url_kwargs)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create(self) -> None:
        view = BackgroundTaskResultViewSet.as_view({'post': 'create'})

        request: Request = self.factory.post(
            self.list_url,
            {
                'chat_ids': [self.bot_chat.id],
                'completed_date': self.current_datetime.isoformat(),
            },
            format='json',
        )
        assert_view_basic_protected(
            view, request, self.hub.service_token, **self.list_url_kwargs
        )

        force_authenticate(request, self.hub, self.hub.service_token)  # type: ignore [arg-type]

        BackgroundTaskResult.objects.bulk_create(
            BackgroundTaskResult(
                task=self.background_task, completed_date=self.current_datetime
            )
            for _ in range(10)
        )

        response: Response = view(request, **self.list_url_kwargs)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.background_task.results.count(), 10)
        self.assertTrue(
            self.background_task.results.filter(chats=self.bot_chat).exists()
        )

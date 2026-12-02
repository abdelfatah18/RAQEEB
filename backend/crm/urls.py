from rest_framework.routers import DefaultRouter

from .views import CompanyViewSet, ContactViewSet, DealViewSet, NoteViewSet, TaskViewSet

router = DefaultRouter()
router.register("companies", CompanyViewSet, basename="company")
router.register("contacts", ContactViewSet, basename="contact")
router.register("deals", DealViewSet, basename="deal")
router.register("tasks", TaskViewSet, basename="task")
router.register("notes", NoteViewSet, basename="note")
urlpatterns = router.urls

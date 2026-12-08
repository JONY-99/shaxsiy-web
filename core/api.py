from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import LANGS, Article, Certificate, Customer, Order, Page, PageView, Project, Service
from .utils import device_of, find_customer, visitor_hash


class LangSerializer(serializers.ModelSerializer):
    """x_uz / x_ru / x_en maydonlarini so'ralgan tilda bitta `x` ga aylantiradi."""

    def to_representation(self, obj):
        lang = self.context.get("lang", "uz")
        data = super().to_representation(obj)
        out = {}
        for k, v in data.items():
            if k[-3:] in ("_uz", "_ru", "_en"):
                if k.endswith("_" + lang):
                    out[k[:-3]] = v or data.get(k[:-3] + "_uz", "")
            else:
                out[k] = v
        return out

    def _abs(self, m):
        if not m:
            return None
        req = self.context.get("request")
        return req.build_absolute_uri(m.file.url) if req else m.file.url


HIDE = ("status", "publish_at", "order", "created_at", "updated_at", "og_image", "canonical_url", "noindex", "keywords")


class ProjectSer(LangSerializer):
    cover = serializers.SerializerMethodField()

    def get_cover(self, o):
        return self._abs(o.cover)

    class Meta:
        model = Project
        exclude = HIDE + ("meta_title_uz", "meta_title_ru", "meta_title_en",
                          "meta_description_uz", "meta_description_ru", "meta_description_en")


class ArticleSer(LangSerializer):
    cover = serializers.SerializerMethodField()
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="slug")
    category = serializers.SlugRelatedField(read_only=True, slug_field="slug")

    def get_cover(self, o):
        return self._abs(o.cover)

    class Meta:
        model = Article
        exclude = HIDE + ("meta_title_uz", "meta_title_ru", "meta_title_en",
                          "meta_description_uz", "meta_description_ru", "meta_description_en")


class ServiceSer(LangSerializer):
    image = serializers.SerializerMethodField()

    def get_image(self, o):
        return self._abs(o.image)

    class Meta:
        model = Service
        exclude = ("status", "publish_at", "order", "created_at", "updated_at")


class CertSer(LangSerializer):
    image = serializers.SerializerMethodField()

    def get_image(self, o):
        return self._abs(o.image)

    class Meta:
        model = Certificate
        exclude = ("status", "publish_at", "order", "created_at", "updated_at")


class PageSer(LangSerializer):
    cover = serializers.SerializerMethodField()
    blocks = serializers.SerializerMethodField()

    def get_cover(self, o):
        return self._abs(o.cover)

    def get_blocks(self, o):
        lang = self.context.get("lang", "uz")
        return [{"kind": b.kind, "title": b.tr("title", lang), "body": b.tr("body", lang),
                 "image": self._abs(b.image), "button_url": b.button_url,
                 "button_text": b.tr("button_text", lang)} for b in o.blocks.all()]

    class Meta:
        model = Page
        exclude = HIDE + ("meta_title_uz", "meta_title_ru", "meta_title_en",
                          "meta_description_uz", "meta_description_ru", "meta_description_en")


class LangViewSet(viewsets.ReadOnlyModelViewSet):
    model = None

    def get_queryset(self):
        qs = self.model.objects.live()
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        lang = self.request.query_params.get("lang", "uz")
        ctx["lang"] = lang if lang in LANGS else "uz"
        return ctx


class ProjectViewSet(LangViewSet):
    model, serializer_class, lookup_field = Project, ProjectSer, "slug"


class ArticleViewSet(LangViewSet):
    model, serializer_class, lookup_field = Article, ArticleSer, "slug"


class ServiceViewSet(LangViewSet):
    model, serializer_class = Service, ServiceSer


class CertificateViewSet(LangViewSet):
    model, serializer_class = Certificate, CertSer


class PageViewSet(LangViewSet):
    model, serializer_class, lookup_field = Page, PageSer, "slug"


# ------------------------------------------------------------------ buyurtma
class OrderIn(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    telegram = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    service = serializers.IntegerField(required=False, allow_null=True, default=None)
    message = serializers.CharField(max_length=3000, required=False, allow_blank=True, default="")
    lang = serializers.CharField(max_length=2, required=False, default="uz")
    website = serializers.CharField(required=False, allow_blank=True, default="")  # honeypot

    def validate(self, d):
        if not (d["phone"] or d["telegram"] or d["email"]):
            raise serializers.ValidationError("Telefon, Telegram yoki email kiriting.")
        return d


class OrderCreate(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "orders"

    def post(self, request):
        s = OrderIn(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        if d["website"]:  # bot
            return Response({"ok": True}, status=201)
        c = find_customer(d["phone"], d["telegram"], d["email"])
        if not c:
            c = Customer(name=d["name"], phone=d["phone"], telegram=d["telegram"], email=d["email"])
        else:
            c.name = d["name"]
            if d["phone"]:
                c.phone = d["phone"]
            if d["telegram"]:
                c.telegram = d["telegram"]
            if d["email"]:
                c.email = d["email"]
        c.last_contact = timezone.now()
        c.save()
        service = Service.objects.live().filter(pk=d["service"]).first() if d["service"] else None
        Order.objects.create(customer=c, service=service, message=d["message"],
                             lang=d["lang"] if d["lang"] in LANGS else "uz")
        return Response({"ok": True}, status=201)


class Track(APIView):
    """Faqat foydalanuvchi roziligi bilan chaqiriladi (frontend tekshiradi)."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "track"

    def post(self, request):
        ua = request.META.get("HTTP_USER_AGENT", "")
        path = str(request.data.get("path", ""))[:300]
        if "bot" in ua.lower() or not path.startswith("/") or path.startswith(("/admin", "/panel", "/preview")):
            return Response(status=204)
        lang = path.split("/")[1] if path.split("/")[1:2] and path.split("/")[1] in LANGS else ""
        PageView.objects.create(path=path, lang=lang, device=device_of(ua), visitor=visitor_hash(request))
        return Response(status=204)

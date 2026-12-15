from datetime import timedelta
from io import BytesIO

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from rest_framework import serializers, mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from django.db.models import Q

from .domain_permissions import administra_terreno, puede_invitar
from .models import Invitacion, CambioDuracion, PuntosAcceso
from .services import canjear_invitacion, registrar_acceso
from logs.serializers import RegistroAccesoSerializer


class CamposEstrictos:
    def to_internal_value(self, data):
        if hasattr(data, 'keys'):
            extras = set(data) - set(self.fields)
            if extras:
                raise serializers.ValidationError({k: 'Campo no admitido.' for k in extras})
        return super().to_internal_value(data)


class CrearInvitacionSerializer(CamposEstrictos, serializers.Serializer):
    nombre_invitado = serializers.CharField(min_length=3, max_length=150)
    acceso = serializers.PrimaryKeyRelatedField(queryset=PuntosAcceso.objects.select_related('terreno'))


class DuracionSerializer(CamposEstrictos, serializers.Serializer):
    duracion_minutos = serializers.IntegerField(min_value=1, max_value=1440)


class InvitacionSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(read_only=True)
    link_qr = serializers.SerializerMethodField()

    def get_link_qr(self, obj):
        return self.context['request'].build_absolute_uri(reverse('invitacion-qr', args=[obj.pk]))

    class Meta:
        model = Invitacion
        fields = ['id', 'solicitante', 'nombre_invitado', 'acceso', 'emitida_en',
                  'duracion_minutos', 'vence_en', 'estado', 'link_qr', 'codigo_qr']
        read_only_fields = fields


class InvitacionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                        mixins.CreateModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = InvitacionSerializer
    ordering_fields = ['id', 'emitida_en', 'vence_en', 'nombre_invitado']
    ordering = ['-emitida_en', '-id']

    def get_queryset(self):
        return Invitacion.objects.select_related('acceso__terreno').filter(
            Q(solicitante=self.request.user) | Q(acceso__terreno__administrador=self.request.user),
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return CrearInvitacionSerializer
        if self.action == 'duracion':
            return DuracionSerializer
        return InvitacionSerializer

    @transaction.atomic
    def create(self, request):
        datos = CrearInvitacionSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        punto = datos.validated_data['acceso']
        if not puede_invitar(request.user, punto):
            raise PermissionDenied('No tienes autoridad para invitar a este acceso.')
        duracion = punto.terreno.duracion_invitacion_minutos
        invitacion = Invitacion.objects.create(
            solicitante=request.user, acceso=punto,
            nombre_invitado=datos.validated_data['nombre_invitado'],
            duracion_minutos=duracion, vence_en=timezone.now() + timedelta(minutes=duracion),
        )
        # El vencimiento se calcula exactamente desde el instante persistido de emisión.
        invitacion.vence_en = invitacion.emitida_en + timedelta(minutes=duracion)
        invitacion.save(update_fields=['vence_en'])
        return Response(InvitacionSerializer(invitacion, context={'request': request}).data, status=201)

    @action(detail=True, methods=['get'])
    def qr(self, request, pk=None):
        import qrcode
        import qrcode.image.svg
        invitacion = self.get_object()
        imagen = qrcode.make(invitacion.codigo_qr, image_factory=qrcode.image.svg.SvgPathImage)
        buffer = BytesIO()
        imagen.save(buffer)
        response = HttpResponse(buffer.getvalue(), content_type='image/svg+xml')
        response['Cache-Control'] = 'no-store'
        return response

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def revocar(self, request, pk=None):
        invitacion = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        if invitacion.estado != 'vigente':
            raise serializers.ValidationError('Solo se revocan invitaciones vigentes.')
        invitacion.revocada_en = timezone.now()
        invitacion.save(update_fields=['revocada_en'])
        return Response(InvitacionSerializer(invitacion, context={'request': request}).data)

    @action(detail=True, methods=['patch'])
    @transaction.atomic
    def duracion(self, request, pk=None):
        invitacion = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        if not administra_terreno(request.user, invitacion.acceso.terreno):
            raise PermissionDenied('Solo el administrador del terreno ajusta la duración.')
        datos = DuracionSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        minutos = datos.validated_data['duracion_minutos']
        vencimiento = invitacion.emitida_en + timedelta(minutes=minutos)
        if invitacion.estado != 'vigente' or vencimiento <= timezone.now():
            raise serializers.ValidationError('La invitación debe seguir vigente; no se reactiva ni se retrocede a un vencimiento pasado.')
        CambioDuracion.objects.create(terreno=invitacion.acceso.terreno, invitacion=invitacion,
                                     actor=request.user, anterior=invitacion.duracion_minutos, nueva=minutos)
        invitacion.duracion_minutos = minutos
        invitacion.vence_en = vencimiento
        invitacion.save(update_fields=['duracion_minutos', 'vence_en'])
        return Response(InvitacionSerializer(invitacion, context={'request': request}).data)


class CanjeSerializer(CamposEstrictos, serializers.Serializer):
    codigo_qr = serializers.CharField(max_length=128)
    acceso = serializers.IntegerField(min_value=1)


class CanjeInvitacionView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'canje_qr'

    def post(self, request):
        datos = CanjeSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        punto = get_object_or_404(PuntosAcceso.objects.select_related('terreno'), pk=datos.validated_data['acceso'])
        return Response(canjear_invitacion(codigo=datos.validated_data['codigo_qr'], punto=punto), status=201)





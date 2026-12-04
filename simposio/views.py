import datetime
import io
import json
import logging
import re

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.cache import cache
from django.core.paginator import Paginator
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import FormView, TemplateView, UpdateView

from admissions.views import AdminRequiredMixin, admin_required
from config.exports import sanitize_spreadsheet_value
from dashboard.views import StaffRequiredMixin

from .forms import InscripcionForm, SimposioForm
from .models import Asistencia, Inscripcion, Simposio
from .utils import (
    calendar_ics, check_in, extract_ticket_uuid, format_event_dates, generate_certificate_pdf,
    give_seats, google_calendar_links, release_unconfirmed_seats, send_certificate_emails,
    send_confirmation_email, send_rsvp_emails, send_virtual_link_emails, ticket_qr_data_uri, ticket_qr_png,
)

logger = logging.getLogger(__name__)

# Registrations per IP per hour. Generous on purpose: a whole university or
# company often shares one public IP.
RATE_LIMIT_PER_HOUR = 20
MIN_FILL_SECONDS = 3
# Seats handed out from the waiting list per click (each one sends an e-mail).
SEATS_PER_BATCH = 25
# "Confirm your attendance" e-mails per click, and how long a person is left
# alone before a reminder can go out.
RSVP_PER_BATCH = 25
RSVP_REMINDER_HOURS = 12


def staff_required(view_func):
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_staff or u.is_superuser),
        login_url='/acceso/',
    )(view_func)


def _is_admin(user):
    return user.is_authenticated and (user.is_superuser or (user.is_staff and user.is_admin))


def _client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '') or None


def get_public_simposio(request):
    """Current edition, or 404. Unpublished editions are a preview for admins."""
    simposio = Simposio.objects.actual()
    if simposio is None:
        raise Http404('No hay simposio')
    if not simposio.is_published and not _is_admin(request.user):
        raise Http404('Simposio sin publicar')
    return simposio


# =====================================================================
# Public
# =====================================================================

class LandingView(TemplateView):
    template_name = 'simposio/landing.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        simposio = get_public_simposio(self.request)
        context.update({
            'simposio': simposio,
            'event_dates': format_event_dates(simposio),
            'countdown_iso': self._countdown_iso(simposio),
            'date_block': self._date_block(simposio),
            'maps_query': ', '.join(
                p for p in (simposio.venue, simposio.address, simposio.city) if p
            ),
        })
        return context

    @staticmethod
    def _date_block(simposio):
        """Parts of the cover date block: «3 y 4» / «diciembre» / «2026»."""
        start, end = simposio.starts_on, simposio.last_day
        if not start:
            return None
        days = str(start.day)
        if simposio.is_multiday and (start.year, start.month) == (end.year, end.month):
            joiner = ' y ' if (end - start).days == 1 else ' al '
            days = f'{start.day}{joiner}{end.day}'
        return {'days': days, 'month': date_format(start, 'F').lower(), 'year': start.year}

    @staticmethod
    def _countdown_iso(simposio):
        """Start of the first session (first time in the agenda, else 8:00), Bogotá time."""
        if not simposio.starts_on:
            return ''
        hour, minute = 8, 0
        for item in simposio.agenda_items:
            match = re.match(r'\s*(\d{1,2}):(\d{2})', item.get('time', ''))
            if match and int(match.group(1)) < 24 and int(match.group(2)) < 60:
                hour, minute = int(match.group(1)), int(match.group(2))
                break
        start = timezone.make_aware(
            datetime.datetime.combine(simposio.starts_on, datetime.time(hour, minute))
        )
        return start.isoformat()


class RegistroView(FormView):
    template_name = 'simposio/registro.html'
    form_class = InscripcionForm

    def dispatch(self, request, *args, **kwargs):
        self.simposio = get_public_simposio(request)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'simposio': self.simposio,
            'event_dates': format_event_dates(self.simposio),
            'form_token': TimestampSigner().sign('simposio'),
        })
        return context

    def post(self, request, *args, **kwargs):
        if not self.simposio.accepts_registrations:
            return redirect('simposio:registro')
        return super().post(request, *args, **kwargs)

    def _token_error(self, token):
        """Signed-timestamp check: rejects missing/forged tokens and instant submits."""
        if not token:
            return 'Error en el formulario. Por favor recarga la página.'
        signer = TimestampSigner()
        try:
            signer.unsign(token, max_age=86400)
        except SignatureExpired:
            return 'La sesión del formulario ha expirado. Por favor recarga la página.'
        except BadSignature:
            return 'Error en el formulario. Por favor recarga la página.'
        try:
            signer.unsign(token, max_age=MIN_FILL_SECONDS)
        except SignatureExpired:
            return None  # took longer than the minimum: a human
        return 'Por favor toma un momento para completar el formulario.'

    def form_valid(self, form):
        error = self._token_error(form.cleaned_data.get('form_token', ''))
        if error:
            form.add_error(None, error)
            return self.form_invalid(form)

        ip = _client_ip(self.request)
        rate_key = f'simposio_rate_{ip}'
        attempts = cache.get(rate_key, 0)
        if attempts >= RATE_LIMIT_PER_HOUR:
            form.add_error(None, 'Se han enviado demasiadas inscripciones desde esta red. Intenta más tarde.')
            return self.form_invalid(form)

        email = form.cleaned_data['email']
        duplicate = False
        try:
            with transaction.atomic():
                # Lock the edition row so two simultaneous sign-ups can't both
                # take the last seat.
                simposio = Simposio.objects.select_for_update().get(pk=self.simposio.pk)
                existing = simposio.inscripciones.filter(email=email).first()
                if existing:
                    inscripcion, duplicate = existing, True
                elif not simposio.accepts_registrations:
                    form.add_error(None, 'Las inscripciones están cerradas.')
                    return self.form_invalid(form)
                else:
                    inscripcion = form.save(commit=False)
                    inscripcion.simposio = simposio
                    inscripcion.ip_address = ip
                    if (inscripcion.modality == Inscripcion.Modality.IN_PERSON
                            and simposio.in_person_waitlisted):
                        # Room full (or people already waiting): in line for a seat.
                        inscripcion.status = Inscripcion.Status.WAITLIST
                    inscripcion.save()
        except IntegrityError:
            inscripcion = self.simposio.inscripciones.get(email=email)
            duplicate = True

        cache.set(rate_key, attempts + 1, 3600)

        if duplicate:
            # Someone typing an e-mail that is already registered only gets the
            # ticket re-sent to that address: never shown on screen.
            resend_key = f'simposio_resend_{inscripcion.pk}'
            if not inscripcion.is_cancelled and not cache.get(resend_key):
                cache.set(resend_key, True, 600)
                self._send(inscripcion)
            self.request.session['simposio_ya_inscrito'] = True
            self.request.session.pop('simposio_ticket', None)
        else:
            self._send(inscripcion)
            self.request.session['simposio_ticket'] = str(inscripcion.uuid)
            self.request.session.pop('simposio_ya_inscrito', None)

        return redirect('simposio:gracias')

    @staticmethod
    def _send(inscripcion):
        try:
            send_confirmation_email(inscripcion)
        except Exception:
            # The registration stands; the ticket is on screen and can be re-sent.
            logger.exception(
                'Fallo al enviar la confirmación de la inscripción %s', inscripcion.pk,
            )


class GraciasView(TemplateView):
    template_name = 'simposio/gracias.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        simposio = get_public_simposio(self.request)
        inscripcion = None
        ticket = self.request.session.get('simposio_ticket')
        if ticket:
            inscripcion = Inscripcion.objects.filter(uuid=ticket, simposio=simposio).first()
        context.update({
            'simposio': simposio,
            'inscripcion': inscripcion,
            'ya_inscrito': self.request.session.get('simposio_ya_inscrito', False),
        })
        return context


class EntradaView(TemplateView):
    """The ticket: QR, event facts and, after the event, the certificate."""
    template_name = 'simposio/entrada.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        inscripcion = get_object_or_404(
            Inscripcion.objects.select_related('simposio'), uuid=kwargs['uuid'],
        )
        context.update({
            'inscripcion': inscripcion,
            'simposio': inscripcion.simposio,
            'event_dates': format_event_dates(inscripcion.simposio),
            'qr_data_uri': (
                ticket_qr_data_uri(inscripcion)
                if inscripcion.is_confirmed and not inscripcion.is_virtual else None
            ),
            'asistencias': inscripcion.asistencias.order_by('day'),
            'calendar_links': google_calendar_links(inscripcion.simposio, virtual=inscripcion.is_virtual),
        })
        return context


class ConfirmarAsistenciaView(TemplateView):
    """Where the "confirm your attendance" e-mail lands (in-person seats).

    The answer is only written on POST, so mail scanners that open the link
    never confirm or cancel anything. «No» frees the seat for the waiting list;
    «virtual» frees it too and keeps the person registered online.
    """
    template_name = 'simposio/confirmar_asistencia.html'

    def get_inscripcion(self):
        return get_object_or_404(
            Inscripcion.objects.select_related('simposio'), uuid=self.kwargs['uuid'],
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        inscripcion = self.get_inscripcion()
        context.update({
            'inscripcion': inscripcion,
            'simposio': inscripcion.simposio,
            'event_dates': format_event_dates(inscripcion.simposio),
            'can_go_virtual': self._can_go_virtual(inscripcion),
        })
        return context

    @staticmethod
    def _can_go_virtual(inscripcion):
        """Seat holders, and people whose seat was released in this round."""
        return inscripcion.holds_seat or (
            inscripcion.is_cancelled and not inscripcion.is_virtual
            and bool(inscripcion.rsvp_sent_at)
        )

    def post(self, request, *args, **kwargs):
        answer = request.POST.get('answer', '')
        went_virtual = False
        with transaction.atomic():
            inscripcion = get_object_or_404(
                Inscripcion.objects.select_for_update(), uuid=self.kwargs['uuid'],
            )
            if answer == 'si' and inscripcion.holds_seat:
                inscripcion.rsvp_answer = Inscripcion.Rsvp.YES
            elif answer == 'no' and inscripcion.holds_seat:
                inscripcion.rsvp_answer = Inscripcion.Rsvp.NO
                inscripcion.status = Inscripcion.Status.CANCELLED
            elif answer == 'virtual' and self._can_go_virtual(inscripcion):
                inscripcion.rsvp_answer = Inscripcion.Rsvp.VIRTUAL
                inscripcion.modality = Inscripcion.Modality.VIRTUAL
                inscripcion.status = Inscripcion.Status.CONFIRMED
                went_virtual = True
            else:
                return redirect(inscripcion.get_rsvp_path())
            inscripcion.rsvp_answered_at = timezone.now()
            inscripcion.save(update_fields=[
                'rsvp_answer', 'rsvp_answered_at', 'status', 'modality', 'updated_at',
            ])
        if went_virtual:
            try:
                send_confirmation_email(
                    Inscripcion.objects.select_related('simposio').get(pk=inscripcion.pk)
                )
            except Exception:
                logger.exception(
                    'Fallo al enviar la confirmación virtual de la inscripción %s', inscripcion.pk,
                )
        return redirect(inscripcion.get_rsvp_path())


def entrada_ics(request, uuid):
    """The symposium dates as a calendar file, worded for the registration's modality."""
    inscripcion = get_object_or_404(Inscripcion.objects.select_related('simposio'), uuid=uuid)
    response = HttpResponse(
        calendar_ics(inscripcion.simposio, virtual=inscripcion.is_virtual),
        content_type='text/calendar; charset=utf-8',
    )
    response['Content-Disposition'] = 'attachment; filename="simposio.ics"'
    return response


def entrada_qr(request, uuid):
    """QR as a PNG, so e-mail clients can load it as a normal image."""
    inscripcion = get_object_or_404(Inscripcion, uuid=uuid, status=Inscripcion.Status.CONFIRMED)
    response = HttpResponse(ticket_qr_png(inscripcion), content_type='image/png')
    response['Cache-Control'] = 'private, max-age=86400'
    return response


def certificado(request, uuid):
    inscripcion = get_object_or_404(Inscripcion.objects.select_related('simposio'), uuid=uuid)
    if not inscripcion.can_get_certificate:
        messages.info(request, 'Tu certificado todavía no está disponible.')
        return redirect(inscripcion.get_ticket_path())
    pdf = generate_certificate_pdf(inscripcion)
    response = HttpResponse(pdf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="certificado-simposio-{inscripcion.code}.pdf"'
    return response


class VerificarCertificadoView(TemplateView):
    """Public page behind the certificate's QR: is this certificate real?"""
    template_name = 'simposio/verificar_certificado.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        inscripcion = get_object_or_404(
            Inscripcion.objects.select_related('simposio'), uuid=kwargs['uuid'],
        )
        document = inscripcion.document_number
        context.update({
            'inscripcion': inscripcion,
            'simposio': inscripcion.simposio,
            'event_dates': format_event_dates(inscripcion.simposio),
            'valid': inscripcion.can_get_certificate,
            # Enough to recognise the holder, not enough to copy the ID.
            'masked_document': '•' * max(len(document) - 3, 0) + document[-3:] if document else '',
        })
        return context


# =====================================================================
# Portal (/portal/simposio/)
# =====================================================================

def get_admin_simposio():
    simposio = Simposio.objects.actual()
    if simposio is None:
        simposio = Simposio.objects.create(title='Simposio Nuclear Colombiano')
    return simposio


def _back(request, fallback='simposio_admin:list'):
    target = request.POST.get('next') or ''
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect(fallback)


# Said no, moved to virtual, or lost the seat for not answering.
RSVP_DECLINED = (
    Q(rsvp_answer__in=[Inscripcion.Rsvp.NO, Inscripcion.Rsvp.VIRTUAL])
    | Q(status=Inscripcion.Status.CANCELLED, rsvp_sent_at__isnull=False)
)


def _filtered_inscripciones(request, simposio):
    today = timezone.localdate()
    queryset = simposio.inscripciones.annotate(
        dias=Count('asistencias', distinct=True),
        hoy=Count('asistencias', filter=Q(asistencias__day=today), distinct=True),
    )
    search = request.GET.get('q', '').strip()
    if search:
        queryset = queryset.filter(
            Q(first_name__icontains=search) | Q(last_name__icontains=search)
            | Q(email__icontains=search) | Q(document_number__icontains=search)
            | Q(institution__icontains=search) | Q(uuid__istartswith=search)
        )
    estado = request.GET.get('estado', '')
    if estado == 'asistieron':
        queryset = queryset.filter(dias__gt=0)
    elif estado == 'sin_asistencia':
        queryset = queryset.filter(dias=0, status=Inscripcion.Status.CONFIRMED)
    elif estado == 'espera':
        queryset = queryset.filter(status=Inscripcion.Status.WAITLIST)
    elif estado == 'canceladas':
        queryset = queryset.filter(status=Inscripcion.Status.CANCELLED)
    elif estado in ('confirmaron', 'sin_responder', 'sin_pedir'):
        queryset = queryset.filter(
            status=Inscripcion.Status.CONFIRMED, modality=Inscripcion.Modality.IN_PERSON,
        )
        if estado == 'confirmaron':
            queryset = queryset.filter(rsvp_answer=Inscripcion.Rsvp.YES)
        else:
            queryset = queryset.filter(rsvp_answer='', rsvp_sent_at__isnull=(estado == 'sin_pedir'))
    elif estado == 'no_asisten':
        queryset = queryset.filter(RSVP_DECLINED)
    tipo = request.GET.get('tipo', '')
    if tipo in Inscripcion.AttendeeType.values:
        queryset = queryset.filter(attendee_type=tipo)
    modalidad = request.GET.get('modalidad', '')
    if modalidad in Inscripcion.Modality.values:
        queryset = queryset.filter(modality=modalidad)
    if estado == 'espera':
        # The waiting list reads in line order: the next one to get a seat first.
        return queryset.order_by('created_at', 'pk')
    return queryset.order_by('-created_at')


class InscripcionListView(AdminRequiredMixin, TemplateView):
    template_name = 'simposio/portal/list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        simposio = get_admin_simposio()
        today = timezone.localdate()
        confirmed = simposio.inscripciones.filter(status=Inscripcion.Status.CONFIRMED)
        attended = confirmed.filter(asistencias__isnull=False).distinct().count()

        page = Paginator(_filtered_inscripciones(self.request, simposio), 25).get_page(
            self.request.GET.get('page')
        )
        params = self.request.GET.copy()
        params.pop('page', None)

        pending_certificates = 0
        if simposio.certificates_enabled:
            pending_certificates = sum(
                1 for i in confirmed.filter(certificate_sent_at__isnull=True)
                .prefetch_related('asistencias')
                if i.can_get_certificate
            )

        waitlist_ids = list(simposio.waitlist.values_list('pk', flat=True))
        for inscripcion in page:
            if inscripcion.status == Inscripcion.Status.WAITLIST:
                inscripcion.position = waitlist_ids.index(inscripcion.pk) + 1

        holders = simposio.seat_holders
        rsvp_pending = simposio.rsvp_pending
        rsvp_unasked = holders.filter(rsvp_answer='', rsvp_sent_at__isnull=True).count()
        rsvp_remindable = rsvp_pending.filter(
            rsvp_sent_at__lt=timezone.now() - datetime.timedelta(hours=RSVP_REMINDER_HOURS),
        ).count()

        virtual_unsent = simposio.virtual_attendees.filter(virtual_link_sent_at__isnull=True).count()
        context.update({
            'virtual_unsent': virtual_unsent,
            'virtual_to_send': min(virtual_unsent, RSVP_PER_BATCH),
            'virtual_sent': simposio.virtual_attendees.filter(virtual_link_sent_at__isnull=False).count(),
            'rsvp_yes': holders.filter(rsvp_answer=Inscripcion.Rsvp.YES).count(),
            'rsvp_pending': rsvp_pending.count(),
            'rsvp_releasable': rsvp_pending.filter(asistencias__isnull=True).count(),
            'rsvp_unasked': rsvp_unasked,
            'rsvp_to_ask': min(rsvp_unasked, RSVP_PER_BATCH),
            'rsvp_to_remind': min(rsvp_remindable, RSVP_PER_BATCH),
            'rsvp_declined': simposio.inscripciones.filter(RSVP_DECLINED).count(),
            'rsvp_batch': RSVP_PER_BATCH,
            'simposio': simposio,
            'event_dates': format_event_dates(simposio),
            'page_obj': page,
            'waitlist_count': len(waitlist_ids),
            'seats_to_give': min(simposio.seats_left, len(waitlist_ids), SEATS_PER_BATCH),
            'querystring': params.urlencode(),
            'total_confirmed': confirmed.count(),
            'total_in_person': confirmed.filter(modality=Inscripcion.Modality.IN_PERSON).count(),
            'total_virtual': confirmed.filter(modality=Inscripcion.Modality.VIRTUAL).count(),
            'total_attended': attended,
            'attended_today': Asistencia.objects.filter(
                inscripcion__simposio=simposio, day=today,
            ).count(),
            'pending_certificates': pending_certificates,
            'tipos': Inscripcion.AttendeeType.choices,
            'q': self.request.GET.get('q', ''),
            'estado': self.request.GET.get('estado', ''),
            'tipo': self.request.GET.get('tipo', ''),
            'modalidad': self.request.GET.get('modalidad', ''),
            'modalidades': Inscripcion.Modality.choices,
        })
        return context


class SimposioConfigView(AdminRequiredMixin, UpdateView):
    form_class = SimposioForm
    template_name = 'simposio/portal/config.html'

    def get_object(self, queryset=None):
        return get_admin_simposio()

    def form_valid(self, form):
        form.save()
        messages.success(self.request, 'Simposio actualizado.')
        return redirect('simposio_admin:config')


class EscanearView(StaffRequiredMixin, TemplateView):
    """Door screen: the phone camera reads the QR and marks attendance."""
    template_name = 'simposio/portal/escanear.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        simposio = get_admin_simposio()
        context.update({
            'simposio': simposio,
            'attended_today': Asistencia.objects.filter(
                inscripcion__simposio=simposio, day=timezone.localdate(),
            ).count(),
            'total_confirmed': simposio.confirmed_count,
        })
        return context


def _checkin_payload(inscripcion, ok, code, message, simposio):
    return {
        'ok': ok,
        'code': code,
        'message': message,
        'name': inscripcion.full_name,
        'detail': ' · '.join(
            p for p in (inscripcion.get_attendee_type_display(), inscripcion.institution) if p
        ),
        'attended_today': Asistencia.objects.filter(
            inscripcion__simposio=simposio, day=timezone.localdate(),
        ).count(),
    }


@staff_required
@require_POST
def checkin_api(request):
    """JSON endpoint used by the scanner. Body: {"code": "<what the QR says>"}."""
    try:
        payload = json.loads(request.body or b'{}')
    except ValueError:
        payload = {}
    ticket = extract_ticket_uuid(str(payload.get('code', '')))
    simposio = get_admin_simposio()
    inscripcion = None
    if ticket:
        inscripcion = Inscripcion.objects.filter(uuid=ticket, simposio=simposio).first()
    if inscripcion is None:
        return JsonResponse({
            'ok': False, 'code': 'unknown',
            'message': 'Este código no corresponde a una inscripción del simposio.',
        })
    ok, code, message, _ = check_in(inscripcion, request.user, Asistencia.Method.QR)
    return JsonResponse(_checkin_payload(inscripcion, ok, code, message, simposio))


class CheckinTicketView(StaffRequiredMixin, TemplateView):
    """Where the QR lands when read with the phone's own camera app.

    GET shows the ticket; attendance is only written on POST, so opening or
    pre-fetching the link never marks anyone as present.
    """
    template_name = 'simposio/portal/checkin_ticket.html'

    def get_inscripcion(self):
        return get_object_or_404(
            Inscripcion.objects.select_related('simposio'), uuid=self.kwargs['uuid'],
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        inscripcion = kwargs.get('inscripcion') or self.get_inscripcion()
        context.update({
            'inscripcion': inscripcion,
            'simposio': inscripcion.simposio,
            'asistencias': inscripcion.asistencias.order_by('day'),
            'today_done': inscripcion.asistencias.filter(day=timezone.localdate()).exists(),
            'result': kwargs.get('result'),
        })
        return context

    def post(self, request, *args, **kwargs):
        inscripcion = self.get_inscripcion()
        ok, code, message, _ = check_in(inscripcion, request.user, Asistencia.Method.QR)
        return self.render_to_response(self.get_context_data(
            inscripcion=inscripcion, result={'ok': ok, 'code': code, 'message': message},
        ))


@admin_required
@require_POST
def asistencia_manual(request, pk):
    inscripcion = get_object_or_404(Inscripcion, pk=pk)
    ok, code, message, _ = check_in(inscripcion, request.user, Asistencia.Method.MANUAL)
    notify = messages.success if code == 'ok' else messages.warning
    notify(request, f'{inscripcion.full_name}: {message}')
    return _back(request)


@admin_required
@require_POST
def asistencia_quitar(request, pk):
    """Undo today's check-in (a ticket scanned by mistake)."""
    inscripcion = get_object_or_404(Inscripcion, pk=pk)
    deleted, _ = inscripcion.asistencias.filter(day=timezone.localdate()).delete()
    if deleted:
        messages.success(request, f'Se quitó la asistencia de hoy de {inscripcion.full_name}.')
    return _back(request)


@admin_required
@require_POST
def inscripcion_estado(request, pk):
    """Cancel or restore a registration (frees or takes a seat)."""
    inscripcion = get_object_or_404(Inscripcion.objects.select_related('simposio'), pk=pk)
    if inscripcion.is_waitlisted:
        inscripcion.status = Inscripcion.Status.CANCELLED
        messages.success(request, f'{inscripcion.full_name} salió de la lista de espera.')
    elif inscripcion.is_confirmed:
        inscripcion.status = Inscripcion.Status.CANCELLED
        messages.success(request, f'Inscripción de {inscripcion.full_name} cancelada.')
    elif (inscripcion.modality == Inscripcion.Modality.IN_PERSON
          and inscripcion.simposio.in_person_waitlisted):
        # No seat to give back: the person returns to the line (by sign-up time).
        inscripcion.status = Inscripcion.Status.WAITLIST
        messages.success(
            request,
            f'{inscripcion.full_name} volvió a la lista de espera: no hay cupo presencial libre.',
        )
    else:
        inscripcion.status = Inscripcion.Status.CONFIRMED
        messages.success(request, f'Inscripción de {inscripcion.full_name} restablecida.')
    inscripcion.save(update_fields=['status', 'updated_at'])
    return _back(request)


def _send_tickets(request, promoted):
    """E-mail the ticket to people who just got a seat; report how it went."""
    failed = []
    for inscripcion in promoted:
        try:
            send_confirmation_email(inscripcion, from_waitlist=True)
        except Exception:
            logger.exception('Fallo al enviar la entrada de la inscripción %s', inscripcion.pk)
            failed.append(inscripcion.email)
    sent = len(promoted) - len(failed)
    if len(promoted) == 1 and sent:
        messages.success(
            request,
            f'{promoted[0].full_name} ya tiene cupo: le enviamos su entrada a {promoted[0].email}.',
        )
    elif sent:
        messages.success(
            request,
            f'{sent} personas pasaron de la lista de espera a tener cupo y recibieron su entrada.',
        )
    if failed:
        messages.error(
            request,
            'Tienen cupo, pero no se pudo enviar el correo a: ' + ', '.join(failed)
            + '. Usa «Reenviar confirmación» en cada una.',
        )


NO_SEATS_MESSAGE = (
    'No hay cupos presenciales libres. Cancela una inscripción presencial '
    'o sube el cupo en «Configurar».'
)


@admin_required
@require_POST
def dar_cupo(request, pk):
    """Give a free seat to one person of the waiting list (any place in line)."""
    inscripcion = get_object_or_404(Inscripcion.objects.select_related('simposio'), pk=pk)
    if not inscripcion.is_waitlisted:
        messages.info(request, f'{inscripcion.full_name} no está en la lista de espera.')
        return _back(request)
    promoted = give_seats(inscripcion.simposio, [inscripcion])
    if not promoted:
        messages.warning(request, NO_SEATS_MESSAGE)
        return _back(request)
    _send_tickets(request, promoted)
    return _back(request)


@admin_required
@require_POST
def dar_cupos_siguientes(request):
    """Give the free seats to the first people in line (up to one batch)."""
    simposio = get_admin_simposio()
    promoted = give_seats(simposio, list(simposio.waitlist[:SEATS_PER_BATCH]))
    if not promoted:
        if simposio.waitlist_count:
            messages.warning(request, NO_SEATS_MESSAGE)
        else:
            messages.info(request, 'No hay nadie en la lista de espera.')
        return _back(request)
    _send_tickets(request, promoted)
    return _back(request)


@admin_required
@require_POST
def pedir_confirmaciones(request):
    """E-mail the next batch of in-person attendees asking them to confirm.

    `kind=recordatorio` re-sends to the ones who were asked and stay silent.
    """
    simposio = get_admin_simposio()
    reminder = request.POST.get('kind') == 'recordatorio'
    if reminder:
        cutoff = timezone.now() - datetime.timedelta(hours=RSVP_REMINDER_HOURS)
        queryset = simposio.rsvp_pending.filter(rsvp_sent_at__lt=cutoff).order_by('rsvp_sent_at', 'pk')
    else:
        queryset = simposio.seat_holders.filter(
            rsvp_answer='', rsvp_sent_at__isnull=True,
        ).order_by('pk')
    total = queryset.count()
    batch = list(queryset.select_related('simposio')[:RSVP_PER_BATCH])
    if not batch:
        messages.info(request, 'No hay a quién enviarle el correo en este momento.')
        return _back(request)
    sent = send_rsvp_emails(batch)
    failed = len(batch) - len(sent)
    if sent:
        what = 'recordatorios' if reminder else 'correos para confirmar asistencia'
        messages.success(request, f'Se enviaron {len(sent)} {what}.')
    if failed:
        messages.error(request, f'{failed} correos fallaron; se reintentarán en el siguiente envío.')
    remaining = total - len(sent)
    if remaining:
        messages.info(request, f'Quedan {remaining} por enviar: pulsa el botón de nuevo.')
    return _back(request)


@admin_required
@require_POST
def enviar_conexion(request):
    """E-mail the connection link to the next batch of virtual attendees.

    `kind=todos` starts over, so everyone gets it again (e.g. the link changed).
    """
    simposio = get_admin_simposio()
    if not simposio.virtual_url:
        messages.error(request, 'Primero guarda el enlace de conexión virtual en la configuración.')
        return _back(request)
    if request.POST.get('kind') == 'todos':
        simposio.virtual_attendees.update(virtual_link_sent_at=None)
    queryset = simposio.virtual_attendees.filter(virtual_link_sent_at__isnull=True).order_by('pk')
    total = queryset.count()
    batch = list(queryset.select_related('simposio')[:RSVP_PER_BATCH])
    if not batch:
        messages.info(request, 'Todos los inscritos virtuales ya tienen el enlace de conexión.')
        return _back(request)
    sent = send_virtual_link_emails(batch)
    failed = len(batch) - len(sent)
    if sent:
        messages.success(request, f'Se envió el enlace de conexión a {len(sent)} inscritos virtuales.')
    if failed:
        messages.error(request, f'{failed} correos fallaron; se reintentarán en el siguiente envío.')
    remaining = total - len(sent)
    if remaining:
        messages.info(request, f'Quedan {remaining} por enviar: pulsa el botón de nuevo.')
    return _back(request)


@admin_required
@require_POST
def pedir_confirmacion(request, pk):
    """Ask (or remind) one person to confirm attendance."""
    inscripcion = get_object_or_404(Inscripcion.objects.select_related('simposio'), pk=pk)
    if not inscripcion.holds_seat:
        messages.info(request, 'Solo se pide confirmación a quienes tienen cupo presencial.')
    elif send_rsvp_emails([inscripcion]):
        messages.success(request, f'Le pedimos a {inscripcion.email} que confirme su asistencia.')
    else:
        messages.error(request, f'No se pudo enviar el correo a {inscripcion.email}.')
    return _back(request)


@admin_required
@require_POST
def marcar_confirmada(request, pk):
    """Record by hand an answer given by phone or chat (press again to undo)."""
    inscripcion = get_object_or_404(Inscripcion, pk=pk)
    if not inscripcion.holds_seat:
        messages.info(request, 'Solo aplica a quienes tienen cupo presencial.')
        return _back(request)
    if inscripcion.rsvp_confirmed:
        inscripcion.rsvp_answer, inscripcion.rsvp_answered_at = '', None
        messages.success(request, f'Se quitó la confirmación de asistencia de {inscripcion.full_name}.')
    else:
        inscripcion.rsvp_answer = Inscripcion.Rsvp.YES
        inscripcion.rsvp_answered_at = timezone.now()
        messages.success(request, f'{inscripcion.full_name} quedó con la asistencia confirmada.')
    inscripcion.save(update_fields=['rsvp_answer', 'rsvp_answered_at', 'updated_at'])
    return _back(request)


@admin_required
@require_POST
def liberar_sin_confirmar(request):
    """Cancel the in-person registrations that never answered; seats go to the line."""
    simposio = get_admin_simposio()
    released, remaining = release_unconfirmed_seats(simposio, limit=RSVP_PER_BATCH)
    if not released:
        messages.info(request, 'No hay inscripciones sin responder para dar de baja.')
        return _back(request)
    messages.success(
        request,
        f'Se dieron de baja {len(released)} inscripciones que no confirmaron y se les avisó por correo. '
        f'Hay {simposio.seats_left} cupos presenciales libres.',
    )
    if remaining:
        messages.info(request, f'Quedan {remaining} sin responder: pulsa el botón de nuevo.')
    if simposio.waitlist_count:
        messages.info(request, 'Ya puedes dar esos cupos a la lista de espera.')
    return _back(request)


@admin_required
@require_POST
def reenviar_confirmacion(request, pk):
    inscripcion = get_object_or_404(Inscripcion.objects.select_related('simposio'), pk=pk)
    if inscripcion.is_cancelled:
        messages.warning(request, 'La inscripción está cancelada: no se envió el correo.')
        return _back(request)
    try:
        send_confirmation_email(inscripcion)
    except Exception:
        logger.exception('Fallo al reenviar la confirmación de la inscripción %s', pk)
        messages.error(request, f'No se pudo enviar el correo a {inscripcion.email}.')
    else:
        if inscripcion.is_waitlisted:
            messages.success(request, f'Aviso de lista de espera reenviado a {inscripcion.email}.')
        else:
            messages.success(request, f'Entrada reenviada a {inscripcion.email}.')
    return _back(request)


@admin_required
@require_POST
def enviar_certificados(request):
    simposio = get_admin_simposio()
    if not simposio.certificates_enabled:
        messages.warning(request, 'Primero habilita los certificados en la configuración.')
        return redirect('simposio_admin:list')
    sent, failed, remaining = send_certificate_emails(simposio)
    if sent:
        messages.success(request, f'Se enviaron {sent} certificados.')
    if failed:
        messages.error(request, f'{failed} correos fallaron; se reintentarán en el siguiente envío.')
    if remaining:
        messages.info(request, f'Quedan {remaining} por enviar: pulsa «Enviar certificados» de nuevo.')
    elif not sent and not failed:
        messages.info(request, 'No hay certificados pendientes por enviar.')
    return redirect('simposio_admin:list')


class CorreosView(AdminRequiredMixin, TemplateView):
    """The e-mail addresses of a group of registrations, ready to copy and paste."""
    template_name = 'simposio/portal/correos.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        simposio = get_admin_simposio()
        confirmed = simposio.inscripciones.filter(status=Inscripcion.Status.CONFIRMED)
        querysets = {
            'presenciales': ('Presenciales con cupo', simposio.seat_holders),
            'virtuales': ('Virtuales', simposio.virtual_attendees),
            'espera': ('Lista de espera', simposio.waitlist),
            'todos': ('Presenciales y virtuales', confirmed),
        }
        group = self.request.GET.get('grupo', '')
        if group not in querysets:
            group = 'presenciales'
        label, queryset = querysets[group]
        context.update({
            'simposio': simposio,
            'group': group,
            'group_label': label,
            'groups': [(key, name, rows.count()) for key, (name, rows) in querysets.items()],
            'emails': list(queryset.order_by('email').values_list('email', flat=True)),
        })
        return context


@admin_required
def exportar_excel(request):
    """All registrations of the edition (respecting the list filters) as .xlsx."""
    import xlsxwriter

    simposio = get_admin_simposio()
    rows = _filtered_inscripciones(request, simposio).prefetch_related('asistencias')

    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True, 'remove_timezone': True})
    sheet = workbook.add_worksheet('Inscritos')
    header = workbook.add_format({
        'bold': True, 'font_color': '#FFFFFF', 'bg_color': '#1B2A41',
        'border': 1, 'valign': 'vcenter',
    })
    date_fmt = workbook.add_format({'num_format': 'dd/mm/yyyy hh:mm'})
    yes = workbook.add_format({'bg_color': '#DCFCE7', 'font_color': '#166534'})
    off = workbook.add_format({'bg_color': '#FEE2E2', 'font_color': '#991B1B'})
    wait = workbook.add_format({'bg_color': '#FEF3C7', 'font_color': '#92400E'})

    columns = [
        ('Código', 12), ('Nombres', 22), ('Apellidos', 22), ('Modalidad', 12),
        ('Correo', 32), ('Teléfono', 18), ('Asiste como', 22),
        ('Institución', 30), ('Profesión o cargo', 26), ('Ciudad', 18),
        ('Estado', 14), ('Inscrito el', 18), ('Días asistidos', 14),
        ('Fechas de asistencia', 26), ('Certificado enviado', 18),
        ('Confirmó asistencia', 20),
    ]
    for col, (title, width) in enumerate(columns):
        sheet.write(0, col, title, header)
        sheet.set_column(col, col, width)

    clean = sanitize_spreadsheet_value
    for row, i in enumerate(rows, start=1):
        days = sorted(a.day for a in i.asistencias.all())
        values = [
            i.code, clean(i.first_name), clean(i.last_name), i.get_modality_display(),
            clean(i.email), clean(i.phone),
            i.get_attendee_type_display(), clean(i.institution), clean(i.position),
            clean(i.city),
        ]
        for col, value in enumerate(values):
            sheet.write(row, col, value)
        status_fmt = yes if i.is_confirmed else (wait if i.is_waitlisted else off)
        sheet.write(row, 10, i.get_status_display(), status_fmt)
        sheet.write_datetime(row, 11, timezone.localtime(i.created_at).replace(tzinfo=None), date_fmt)
        sheet.write(row, 12, len(days), yes if days else None)
        sheet.write(row, 13, ', '.join(date_format(d, 'd/m/Y') for d in days))
        sheet.write(row, 14, 'Sí' if i.certificate_sent_at else 'No')
        if i.rsvp_answer:
            sheet.write(row, 15, i.get_rsvp_answer_display(), yes if i.rsvp_confirmed else off)
        elif i.rsvp_sent_at:
            sheet.write(row, 15, 'Sin responder', wait)

    sheet.freeze_panes(1, 0)
    sheet.autofilter(0, 0, max(len(rows), 1), len(columns) - 1)
    workbook.close()

    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    filename = f'inscritos_simposio_{timezone.localdate():%Y%m%d}.xlsx'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response

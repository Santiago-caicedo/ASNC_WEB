# CLAUDE.md - ASNC Platform

## Project Overview

This is the **ASNC Platform** (Asociación Nuclear Colombiana) - a Django 6.0 web application for managing membership admissions, digital member cards, email communications, and providing portals for both administrators and members.

**Official Domain:** www.asncol.com
**Contact Email:** info@asncol.com
**Location:** Bucaramanga, Santander, Colombia

**Official Social Media:**
- **LinkedIn:** https://www.linkedin.com/company/asociaci%C3%B3n-nuclear-colombiana/
- **Instagram:** https://www.instagram.com/asncol_oficial
- **Facebook:** https://www.facebook.com/share/1BhF3tqKT7/
- **X (Twitter):** https://x.com/asncol_oficial

**Developed by:** Vadom Data Consulting (https://vadomdata.com/)

## Branches & Scope (IMPORTANT)

The repository has **two branches**:

| Branch | Contents |
|--------|----------|
| `main` | Production platform. Everything documented here lives in `main` **except** the Virtual Classroom. |
| `aula-virtual` | **Work-in-progress LMS** ("Aula Virtual" / `capacitaciones` app). Branched from `main`; will be merged later. |

**Why the split:** the `capacitaciones` LMS (courses, classes, quizzes, certificates, virtual classroom) was moved off `main` so day-to-day platform work continues without it. **Do NOT add capacitaciones code to `main`** — work on the `aula-virtual` branch for anything LMS-related. The `capacitaciones/` folder may still exist physically on `main` but only as ignored `.pyc` files; it is not in `INSTALLED_APPS` on `main`.

Known issues already identified on `aula-virtual` (to fix before merging): AJAX attendance breaks in production because `CSRF_COOKIE_HTTPONLY=True` and the JS reads the cookie; async attendance only auto-tracks for S3 video files (not YouTube/Vimeo); open-ended quiz questions have no manual grading UI; certificate issuance does not enforce minimum attendance/grade.

## Tech Stack

- **Framework**: Django 6.0
- **Database**: PostgreSQL
- **Frontend**: Bootstrap 5.3.0, Bootstrap Icons, Google Fonts (Outfit), anime.js (scroll animations)
- **Forms**: Django Crispy Forms with Bootstrap 5 template pack
- **Auth**: Custom User model with email-based authentication
- **Storage**: django-storages + boto3 (AWS S3 for production)
- **Config**: python-decouple for environment variables
- **Images**: Pillow (for ImageField support)
- **PDF Generation**: ReportLab
- **Excel Export**: XlsxWriter (styled `.xlsx` exports of applications)
- **QR Codes**: qrcode (with PIL support)
- **Date Utilities**: python-dateutil (relativedelta for membership duration)
- **SEO**: django.contrib.sitemaps
- **Analytics**: Google Analytics 4 (gtag.js) - ID: G-1H2FNJ5PB8
- **Email**: SMTP with SSL (BanaHosting/MailChannels)
- **Localization**: Spanish Colombia (es-co), Timezone America/Bogota

## Project Structure

```
asnc_platform/
├── config/                      # Django project settings, URLs, WSGI/ASGI
├── users/                       # Custom User model (email as USERNAME_FIELD)
├── admissions/                  # Membership application workflow
│   └── templates/admissions/    # Form, success page
│       └── emails/              # HTML email templates
├── carnets/                     # Digital member card system
│   ├── models.py                # MemberCard, CardVerification
│   ├── views.py                 # Card generation, verification, photo upload
│   ├── utils.py                 # PDF and QR code generation
│   ├── forms.py                 # PhotoUploadForm, GenerateCardForm, CardSuspendForm, CardRenewForm
│   └── templates/carnets/       # Card templates and emails
├── members/                     # Member portal for associates
│   ├── views.py                 # Member dashboard, card view, profile, password change
│   ├── forms.py                 # ProfileEditForm
│   └── templates/members/       # Member portal templates
├── dashboard/                   # Admin portal for committee members
│   ├── models.py                # SentEmail model (email history)
│   ├── forms.py                 # FeaturedMemberForm, EmailComposeForm
│   ├── templatetags/            # Custom template tags
│   │   └── dashboard_extras.py  # get_item filter for dict access
│   └── templates/dashboard/     # Dashboard templates
│       ├── featured_members/    # CRUD templates for featured members
│       ├── directory/           # Official member directory
│       └── emails/              # Email compose, history, detail templates
├── website/                     # Public-facing pages
│   ├── templates/website/       # Home, About (comités), Events, News, PowerPoint
│   ├── models.py                # FeaturedMember, NewsArticle models
│   ├── views.py                 # HomeView, AboutView, EventsView, News views, enso_data
│   ├── data/enso.json           # Datos del Observatorio ENSO (generados, versionados)
│   └── sitemaps.py              # SEO sitemaps
├── convocatorias/               # Public calls with dynamic form builder
│   ├── models.py                # Convocatoria, ConvocatoriaField, Submission, SubmissionFile
│   ├── views.py                 # Public (list/detail/submit) + admin CRUD/export
│   ├── urls.py / admin_urls.py  # Public routes + /portal/convocatorias/ routes
│   └── templates/convocatorias/ # public/ and admin/ templates
├── gestion/                     # Gestión de comités, single-screen (SUPERADMIN ONLY)
│   ├── models.py                # Comite, MiembroComite (User), Proyecto, Tarea, Nota
│   ├── views.py                 # WorkspaceView + POST action views (guardar/estado/eliminar)
│   ├── forms.py                 # ComiteForm, MiembroForm, ProyectoForm, TareaForm, TareaRapidaForm, NotaForm
│   ├── templatetags/gestion_extras.py  # `iniciales`, `nombre` (user display helpers)
│   ├── migrations/              # 0002 seeds the 6 committees; 0004 drops Persona (users only)
│   └── templates/gestion/       # workspace.html + _tarea, _tarea_rapida, _modales
# capacitaciones/                # LMS — lives on the `aula-virtual` branch, NOT main
├── templates/                   # Base templates
│   ├── base.html                # Main layout with SEO meta tags
│   ├── robots.txt               # SEO robots file
│   ├── emails/                  # Reusable email templates
│   │   └── base_email.html      # ASNC branded email template
│   └── 400.html, 403.html, 404.html, 500.html  # Error pages
├── static/images/               # Static assets (logos, hero images, favicon)
├── media/                       # User uploads (CVs, member photos, card photos)
├── requirements.txt             # Python dependencies
└── .env                         # Environment variables (not in git)
```

## Django Apps

| App | Purpose |
|-----|---------|
| `users` | Custom User model extending AbstractUser, email-based auth, role system (`role`, `can_edit_news`) |
| `admissions` | MembershipApplication model, public form, email notifications, user creation on approval, internal management (contactado/sector/notes), CSV+Excel export |
| `carnets` | Digital member cards with QR verification, PDF generation, photo upload system |
| `members` | Member portal for associates: dashboard, card view/download, profile view/edit, password change, membership duration |
| `dashboard` | Protected admin views, KPIs, application management, directory, featured members CRUD, **news CRUD**, **user/role management**, email mailing |
| `website` | Public pages: homepage, about (with comités), events, **news (blog)**, PowerPoint template |
| `convocatorias` | Public calls (convocatorias) with a dynamic form builder, submissions, file uploads and CSV export |
| `gestion` | **Gestión de comités (superadmin only)**: one screen with committees, members (registered users only), projects with tasks, notes |
| `simposio` | **Simposio** (rama `simposio`): landing pública, inscripción gratuita con cupo, entrada con QR, asistencia por día escaneando el QR, certificado de asistencia en PDF |
| `capacitaciones` | **LMS / Aula Virtual — on the `aula-virtual` branch only, NOT in `main`** |

## Key Models

### User (`users/models.py`)
- Extends `AbstractUser`
- `email` is the primary authentication field (unique)
- `role`: CharField (choices MEMBER | ADMIN, default MEMBER, db_index) — high-level role
- `can_edit_news`: BooleanField - grants access to news CRUD without full admin
- `phone`: CharField - Contact phone number
- `profession`: CharField - Professional title
- `current_job`: CharField - Current position
- `institution`: CharField - Company/Institution
- `linkedin_url`: URLField - LinkedIn profile
- `bio`: TextField - Professional biography
- Standard Django auth fields
- OneToOne relation to `MemberCard` (via `member_card` related_name)
- `is_admin` property: `is_superuser or role == ADMIN`
- `is_news_editor` property: `can_edit_news`
- `profile_completion` property: Calculates profile completion percentage (0-100%)

**Role system & access (5 effective user types):**
| Type | Determined by | Lands on |
|------|---------------|----------|
| Superadmin | `is_superuser` | `/admin/` + everything |
| Admin | `role='ADMIN'` (+staff) | `/portal/` |
| News editor | `can_edit_news=True` | `/portal/noticias/` |
| Associate (member) | `role='MEMBER'` | `/mi-portal/` |
| Course participant | has `participante_capacitacion` (LMS branch) | `/capacitaciones/aula/` |

> Note: `NEWS_EDITOR` was a former `role` value, deprecated in favor of the independent `can_edit_news` flag (migration `users/0004`).

**Access mixins (`dashboard/views.py`):** `StaffRequiredMixin` (any staff), `AdminRequiredMixin` (full admin; also defined in `admissions/views.py`), `NewsEditorRequiredMixin` (news editors or admins).

**Profile Completion Calculation:**
```python
@property
def profile_completion(self):
    fields = ['first_name', 'last_name', 'phone', 'profession',
              'current_job', 'institution', 'linkedin_url', 'bio']
    filled = sum(1 for f in fields if getattr(self, f, None))
    return int((filled / len(fields)) * 100)
```

**Completion Level Badges (in profile.html):**
| Percentage | Badge | Color | Message |
|------------|-------|-------|---------|
| 100% | Completo | Green | "Tu perfil esta completo" |
| 75-99% | Casi listo | Gold | "Solo faltan algunos datos" |
| 50-74% | Buen avance | Blue | "Continua completando tu perfil" |
| < 50% | En progreso | Gray | "Completa tu informacion" |

### MembershipApplication (`admissions/models.py`)
- `uuid`: Unique identifier for tracking
- `first_name`, `last_name`, `email`, `phone` (optional)
- `profession`, `current_job`, `institution`, `linkedin_url`
- `contribution_statement`: TextField for applicant's motivation
- `cv_file`: FileField for CV uploads (to `applications/cvs/`)
- `status`: PENDING | REVIEW | APPROVED | REJECTED | COMPLETED
- `contactado`: BooleanField - committee contact flag (set in admin, not public)
- `sector`: CharField with fixed choices (set by the committee in the admin **after the contact call** — NOT shown on the public form)
- `admin_notes`: Internal committee notes (editable from the application detail)
- `created_at`, `updated_at`: Timestamps
- Ordering: `-created_at` (newest first)
- **Meta:** `verbose_name = 'Solicitud de Ingreso'`

**Sector Choices (fixed, admin-only):** NUCLEAR (Sector Nuclear), MINING (Sector Minero), OIL_GAS (Oil and Gas), ENERGY (Sector Energético), AGRO (Agroindustria / Alimentos), HEALTH (Sector Salud), ACADEMIA (Academia), REGULATORY (Sector Regulatorio), OTHER (Otros).

**Public form (`MembershipApplicationForm`)** collects only: first_name, last_name, email, phone, profession, contribution_statement (+ anti-bot honeypot/timestamp). `contactado`, `sector` and `admin_notes` are managed by the committee in the admin detail.

**Internal management & export:**
- The application list (`/portal/solicitudes/`) is **paginated (15/page)** and shows Sector + Contactado columns.
- The application detail has a "Gestión Interna del Comité" form (selector contactado, selector sector, notes textarea) saved via `update_application_admin`.
- Export of all applications to **CSV** (BOM UTF-8) and **Excel `.xlsx`** (XlsxWriter; colored header + status/contactado/sector cells, frozen header, autofilter) from the "Exportar" dropdown.

**Status Choices (Spanish labels):**
| Code | Label |
|------|-------|
| PENDING | Pendiente de Revisión |
| REVIEW | En Estudio |
| APPROVED | Aprobado |
| REJECTED | Rechazado |
| COMPLETED | Vinculado (Usuario Creado) |

### MemberCard (`carnets/models.py`)
Digital member card for ASNC associates.

**Fields:**
- `uuid`: UUIDField - Unique identifier for verification URL
- `card_number`: CharField - Format: ASNC-YYYY-NNNN (e.g., ASNC-2026-0001)
- `user`: OneToOneField → User (on_delete=PROTECT to prevent accidental deletion)
- `application`: OneToOneField → MembershipApplication (nullable)
- `photo`: ImageField - Member photo (upload to `carnets/photos/`)
- `category`: FOUNDER | ASSOCIATE
- `issue_date`: DateField - Card issue date
- `expiry_date`: DateField - Default: Dec 31 of issue year
- `status`: PENDING_PHOTO | ACTIVE | EXPIRED | SUSPENDED | CANCELLED
- `photo_token`: UUIDField - Unique token for photo upload link
- `photo_token_used`: BooleanField
- `photo_token_created_at`: DateTimeField - Token creation time for expiration control (72 hours)
- `issued_by`: ForeignKey → User (admin who issued)
- `suspension_reason`: TextField
- `created_at`, `updated_at`: Timestamps

**Status Choices:**
| Code | Label |
|------|-------|
| PENDING_PHOTO | Pendiente de Foto |
| ACTIVE | Activo |
| EXPIRED | Expirado |
| SUSPENDED | Suspendido |
| CANCELLED | Cancelado |

**Category Choices:**
| Code | Label |
|------|-------|
| FOUNDER | Fundador |
| ASSOCIATE | Asociado |

**Methods:**
- `generate_card_number()`: Class method to generate next sequential number (uses `select_for_update()` to prevent race conditions)
- `is_valid`: Property to check if card is active and not expired
- `full_name`: Property to get cardholder's name
- `get_verification_url()`: Returns public verification URL

### CardVerification (`carnets/models.py`)
Log of card verification scans (QR code scans).

**Fields:**
- `card`: ForeignKey → MemberCard
- `verified_at`: DateTimeField (auto)
- `ip_address`: GenericIPAddressField
- `user_agent`: TextField

### FeaturedMember (`website/models.py`)
- `full_name`: CharField (200)
- `photo`: ImageField (upload to `featured_members/`)
- `association_position`: CharField - Role in ASNC
- `profession`: CharField
- `professional_trajectory`: TextField
- `linkedin_url`: URLField (optional)
- `is_active`: BooleanField (default True)
- `display_order`: PositiveIntegerField (for sorting)
- `created_at`, `updated_at`: Timestamps
- Ordering: `['display_order', 'full_name']`
- **Meta:** `verbose_name = 'Asociado Destacado'`
- Note: the About page also renders a fixed set of **Comités** (visual only, no DB model).

### NewsArticle (`website/models.py`)
News/blog article shown publicly and managed by admins/news editors.
- `category`: CharField (ASSOCIATION = 'De la Asociación' | NUCLEAR = 'Temática Nuclear')
- `title`, `slug` (unique, auto-generated), `cover_image` (to `news/`)
- `excerpt`: TextField (max 300), `content`: TextField (HTML supported)
- `author`: ForeignKey → User (related_name `news_articles`)
- `is_published`: BooleanField, `published_at`: DateTimeField (auto-set on publish)
- `created_at`, `updated_at`: Timestamps

### HeroSlide (`website/models.py`)
Slides of the carousel that **opens the homepage** (Lanent-style banner, rendered in HTML/CSS instead of a baked image). Managed at `/portal/slides/` by **admins and news editors** (`NewsEditorRequiredMixin`; sidebar "Slides del inicio" in both portals). When no slide is visible the classic hero (with the events box) is shown instead.
- `kicker` (small label: Evento, Alianza…), `title`, `title_en` (shown when the language is EN, via `display_title`)
- `main_image` + `main_style` PHOTO (cover) | LOGO (contained over light facets of the color); `secondary_image` (optional, behind the title band; without it, a gradient of the color)
- `color` TEAL | BLUE | VIOLET | ROSE | GOLD | NAVY — the only thing that changes between slides: frame, tabs, squares, bars and the title band (`hs-c-<color>` sets `--hs`, `--hs-deep`, `--hs-ink` RGB triplets; GOLD uses navy text)
- `link_url` (site path starting with `/` or full http(s) URL, validated in `HeroSlideForm`; the whole slide becomes clickable), `link_label` (default "Ver más")
- `is_active`, `show_until` (optional; the slide hides itself after that day), `display_order`, `created_by`
- `HeroSlideQuerySet.visible()` → active and not expired. Context `hero_slides` in `HomeView`.
- Front-end: `website/_hero_slider.html` + `_hero_slide_stage.html` (the stage is reused by the live preview in `dashboard/slides/form.html`), `static/css/hero_slider.css` (`.hs-` prefix; 16:5 canvas on desktop, 16:7 tablet, stacked photo + band on mobile), `static/js/hero_slider.js` (crossfade, 7 s autoplay, pause button, pauses on hover/focus/hidden tab, arrows, dots, keyboard, swipe; no autoplay with `prefers-reduced-motion`). New static files → run `collectstatic` on deploy.

### Event (`website/models.py`)
Public events, managed **only by the superadmin** at `/portal/eventos/` (`SuperuserRequiredMixin`; sidebar link "Eventos" under Contenido Web, visible only to `is_superuser`).
- `title`, `slug` (auto), `event_type` CONFERENCE|WEBINAR|WORKSHOP|NETWORKING|OTHER, `modality` IN_PERSON|VIRTUAL|HYBRID
- `starts_at`, `ends_at` (optional), `location`, `summary` (≤280, shown on the homepage), `description` (plain text, rendered with `urlize|linebreaks`), `cover_image` (optional, `events/`), `registration_url`, `is_published` (default True), `created_by`
- `EventQuerySet`: `published()`, `upcoming()` (not ended, by `starts_at`), `past()`, `ended()`, `not_ended()`. **An event without `ends_at` stays upcoming until the end of its day.**
- Properties: `end`, `is_past`, `is_ongoing`, `days_until`, `is_multiday`, `start_month` (groups the agenda by month)
- `EventForm` (`dashboard/forms.py`) asks for date / start time / end time / "dura varios días" separately and combines them in `clean()` (Bogotá time).
- **Homepage hero box** (classic hero, shown only when there are **no visible `HeroSlide`s**) shows **all upcoming events**: the nearest one featured (cover, date leaf, CTA) and the rest as compact rows under "También en la agenda" (scrolls when long). Context in `HomeView`: `hero_event`, `hero_more_events`, `hero_event_is_past`. With no upcoming events it shows the **last published event** ("Último evento" · "Finalizado", no registration button); with no events at all, an empty agenda state. News are no longer shown in the hero. The box also shows on mobile (below the hero buttons).
- Public: `/eventos/` (next event + rest grouped by month + past), `/eventos/<slug>/` (detail), `/eventos/<slug>/calendario.ics` (add to calendar). Shared partials `website/_event_*.html`. Events are in the sitemap.

### Convocatoria models (`convocatorias/models.py`)
Public calls with a dynamic form builder.
- **Convocatoria**: uuid, title, slug, description, cover_image, is_active, `opens_at`/`closes_at`, `success_message`, created_by. Property `is_open` (active + within date window); `submissions_count`.
- **ConvocatoriaField**: dynamic form field — `field_type` (TEXT, TEXTAREA, EMAIL, PHONE, NUMBER, DATE, SELECT, CHECKBOX, FILE), `label`, `required`, `help_text`, `placeholder`, `options`, `order`.
- **ConvocatoriaSubmission**: uuid, `data` (JSONField), `submitted_at`, `ip_address`.
- **ConvocatoriaSubmissionFile**: file attachments for FILE-type fields.

### Gestión de comités (`gestion/models.py`)
Single-screen work management for the committees. **Visible only to `is_superuser`** (sidebar link "Gestión de comités"; every view uses `SuperuserRequiredMixin` / `superuser_required`). Mounted at `/portal/gestion/` (namespace `gestion`).

**Only registered users take part.** There is no contacts model: members, project leads and task assignees are all `User` FKs. Migration `0004_solo_usuarios_registrados` removed the former `Persona` model, keeping whatever was already linked to an account.
- **Comite**: `name`, `slug`, `description` ("Propósito"), `coordinator` (FK User), `is_active`, `order`. Seeded by `0002_seed_comites` with the six public committees. `get_absolute_url()` → workspace with `?comite=<pk>`.
- **MiembroComite**: `comite` × `user` (unique together), `rol` COORDINADOR|MIEMBRO, `joined_at`.
- **Proyecto**: `title`, `description`, `comite` (nullable = transversal), `responsable` (FK User), `estado` ACTIVO|PAUSADO|CERRADO, `prioridad` NORMAL|ALTA, `start_date`, `due_date`. Property `is_overdue`. No progress field: the page shows tasks, not bars.
- **Tarea**: `title`, `description`, `comite`, `proyecto` (CASCADE), `asignado_a` (FK User), `estado` PENDIENTE|EN_PROGRESO|COMPLETADA|CANCELADA, `prioridad`, `due_date`, `completed_at` (auto in `save()`). A task without committee inherits its project's. `Tarea.CLOSED_STATES` is used by the sidebar badge (`gestion_vencidas` in `dashboard/context_processors.py`).
- **Nota**: `content`, `author`, attached to one of `comite` / `proyecto` / `tarea`.

**Screen (`gestion/templates/gestion/workspace.html`):** three columns. Left rail: "Vista general" + committees (open/overdue counts). Main, for the chosen committee: header (edit / delete), a one-sentence summary strip (`_resumen.html`), *Proyectos* as cards with a progress ring (`_proyecto_card.html`, done/total annotated in `proyectos_con_avance`); clicking a card opens the **project sheet** (`#modalFicha`, `_ficha.html`, data from `contexto_ficha()`): status segmented control, a written report (ring with %, done/open/overdue/unassigned, next task, days to target), tasks with inline assignee select (`tarea_asignar`) and a one-line add form, workload per person, project notes, print report, edit. The sheet is fetched from `proyectos/<id>/ficha/` and reflected in the URL as `?proyecto=<pk>` (server-rendered and auto-opened on reload, so POSTs from it return with it open). Closed projects in a `<details>`; *Tareas* grouped by due-date horizon (`agrupar_por_horizonte`: Vencidas / Hoy / Próximos 7 días / Más adelante / Sin fecha) with a short help line, a "Nueva tarea" button that opens an inline composer (`_composer.html` → `tarea_rapida`, fields title/proyecto/responsable/fecha/alta), and completed+cancelled in a `<details>`. Right aside: *Integrantes* (avatar, bare role select, remove, add-row with users not yet members) and *Notas*. Without `?comite`, the *Vista general* shows the summary, all open tasks by horizon (rows show committee and project), and transversal projects as cards. Task rows: circular submit-button checkbox (COMPLETADA↔PENDIENTE), title, "Alta" flag, meta line, assignee avatar (dashed "?" when unassigned), due date (red if overdue), "Editar". One Bootstrap modal per entity (`_modales.html`) filled from the trigger's `data-*` by the page script; the same modal serves create/edit and hosts the delete form.

**Design tokens** live on `.ws, .ws-modal` in `workspace.html` (ink/line/paper/wash/navy/gold/late/done). Flat surfaces, hairlines, 14px Outfit, tabular numerals for dates, 44px rows, sentence case, every block has a one-line help text; no gradients, no colored badges, no KPI tiles, no kanban. Gold marks only the selected rail item and the selected project's ring.

**Management command:** `python manage.py cargar_libro_asnc [--dry-run]` loads the committee status from "Libro ASNC.xlsx" (Sept 2026): matches each name against registered users by first/last name; names without an account are mentioned in the project description instead of being assigned, and the command lists them at the end. Idempotent.

### SentEmail (`dashboard/models.py`)
- `subject`: CharField (255)
- `message`: TextField
- `recipients`: TextField (comma-separated emails)
- `recipients_count`: PositiveIntegerField
- `sent_by`: ForeignKey to User (null=True, on_delete=SET_NULL)
- `sent_at`: DateTimeField (auto_now_add)
- `success`: BooleanField (default True)
- `error_message`: TextField (for failed sends)
- Ordering: `['-sent_at']`
- **Meta:** `verbose_name = 'Correo Enviado'`

## URL Structure

```
# Public Website
/                              → Homepage (HomeView) - latest news + Observatorio ENSO
/datos/enso.json               → JSON con la serie ONI, episodios y modelo (enso_data)
/quienes-somos/                → About page with team + comités (AboutView)
/eventos/                      → Events agenda (EventsView)
/eventos/<slug>/               → Event detail (EventDetailView)
/eventos/<slug>/calendario.ics → .ics download (event_ics)
/noticias/                     → Public news list (NewsListView)
/noticias/<slug>/              → Public news detail (NewsDetailView)
/recursos/plantilla-presentacion/ → PowerPoint template page
/politica-de-privacidad/       → Privacy policy
/solicitud/                    → Membership application form (no sector field)
/gracias/                      → Application success page

# Convocatorias (Public)
/convocatorias/                → Public list of active calls
/convocatorias/<slug>/         → Detail + dynamic submission form
/convocatorias/<slug>/gracias/ → Submission success

# Public Card Verification
/verificar/<uuid>/             → Public card verification page (CardVerificationView)

# Card Photo Upload (no login required, token-based)
/carnes/subir-foto/<token>/       → Photo upload form (PhotoUploadView)
/carnes/subir-foto/<token>/exito/ → Photo upload success (PhotoUploadSuccessView)

# SEO
/sitemap.xml                   → Dynamic XML sitemap (home, about, events, application_create)
/robots.txt                    → Robots file for crawlers
/favicon.ico                   → Redirects to S3 static icon

# Member Portal (requires login, regular users)
/mi-portal/                    → Member dashboard (MemberDashboardView)
/mi-portal/carnet/             → View my digital card (MemberCardView)
/mi-portal/carnet/descargar/   → Download card as PDF (MemberCardDownloadView)
/mi-portal/perfil/             → View my profile (MemberProfileView)
/mi-portal/perfil/editar/      → Edit profile (MemberProfileEditView)
/mi-portal/cambiar-contrasena/ → Change password (MemberPasswordChangeView)
/mi-portal/contrasena-actualizada/ → Password changed confirmation

# Admin Dashboard (Protected - staff/superuser only)
/portal/                       → Dashboard home with KPIs
/portal/solicitudes/           → Application list (paginated 15/page)
/portal/solicitudes/exportar/csv/   → Export all applications to CSV
/portal/solicitudes/exportar/excel/ → Export all applications to styled .xlsx
/portal/solicitudes/<id>/      → Application detail
/portal/solicitudes/<id>/cambiar-estado/<status>/  → Change status
/portal/solicitudes/<id>/actualizar-gestion/ → Save contactado/sector/notes (update_application_admin)
/portal/solicitudes/<id>/reenviar-correo-contrasena/ → Resend password setup email

# Directory (Protected)
/portal/directorio/            → Official member directory
/portal/directorio/<id>/       → Member expediente (detailed record)

# Featured Members CRUD (Protected)
/portal/asociados-destacados/              → List featured members
/portal/asociados-destacados/nuevo/        → Create new member
/portal/asociados-destacados/<id>/editar/  → Edit member
/portal/asociados-destacados/<id>/eliminar/ → Delete member

# Carnets - Member URLs (requires login)
/mi-carne/                     → View my digital card (MyCardView)
/mi-carne/descargar/           → Download card as PDF (MyCardDownloadView)

# Carnets Dashboard (Protected - staff/superuser only)
/portal/carnes/                → Card list with filters
/portal/carnes/<id>/           → Card detail
/portal/carnes/<id>/suspender/ → Suspend card form
/portal/carnes/<id>/reactivar/ → Reactivate suspended card
/portal/carnes/<id>/renovar/   → Renew card expiry
/portal/carnes/<id>/reenviar-solicitud/ → Resend photo request email
/portal/carnes/estadisticas/   → Card statistics
/portal/solicitudes/<id>/generar-carne/ → Generate card from application

# News CRUD (Protected - news editors or admins)
/portal/noticias/              → News list
/portal/noticias/nueva/        → Create news
/portal/noticias/<id>/editar/  → Edit news
/portal/noticias/<id>/eliminar/ → Delete news

# Homepage slides CRUD (Protected - news editors or admins)
/portal/slides/                → Slide list (order, color, visible/hidden/expired)
/portal/slides/nuevo/ , /<id>/editar/ , /<id>/eliminar/   → Create / edit (with live preview) / delete

# Events CRUD (Protected - SUPERUSER ONLY)
/portal/eventos/               → Upcoming / drafts / past
/portal/eventos/nuevo/ , /<id>/editar/ , /<id>/eliminar/

# User & Role Management (Protected - admins)
/portal/usuarios/              → User list
/portal/usuarios/<id>/         → User detail
/portal/usuarios/<id>/rol/     → Update user role

# Convocatorias (Protected - admins, under /portal/convocatorias/)
/portal/convocatorias/                        → List
/portal/convocatorias/nueva/                  → Create
/portal/convocatorias/<id>/ , /editar/ , /eliminar/  → Detail / edit / delete
/portal/convocatorias/<id>/campos/            → Manage dynamic fields
/portal/convocatorias/<id>/inscripciones/     → Submissions list
/portal/convocatorias/<id>/inscripciones/exportar/ → Export submissions CSV

# Gestión de comités (Protected - SUPERUSER ONLY, namespace `gestion`)
/portal/gestion/                              → Single screen; ?comite=<id> selects a committee, ?todas=1 shows closed work
/portal/gestion/comites/nuevo/ , /<id>/guardar/ , /<id>/eliminar/       → Comité create / update / delete (POST)
/portal/gestion/comites/<id>/integrantes/agregar/                        → Add a registered user (POST)
/portal/gestion/integrantes/<id>/rol/ , /quitar/                         → Change role / remove (POST)
/portal/gestion/proyectos/nuevo/ , /<id>/guardar/ , /<id>/estado/ , /<id>/eliminar/   (POST)
/portal/gestion/proyectos/<id>/ficha/                                    → Project sheet HTML fragment (GET, loaded into the modal)
/portal/gestion/tareas/rapida/                                           → Quick add from the list row (POST)
/portal/gestion/tareas/nueva/ , /<id>/guardar/ , /<id>/estado/ , /<id>/asignar/ , /<id>/eliminar/   (POST)
/portal/gestion/notas/<kind>/<id>/agregar/ , /portal/gestion/notas/<id>/eliminar/     (kind: comite|proyecto|tarea; POST)
All POST views honor a local `next` and otherwise return to `?comite=<id>`.

# Email Module (Protected)
/portal/correos/               → Email history list
/portal/correos/redactar/      → Compose new email
/portal/correos/<id>/          → Email detail view

# Authentication
/acceso/                       → Login page
/salir/                        → Logout

# Password Management
/password/set/<uidb64>/<token>/ → Set password (first time)
/password/reset/               → Password reset request
/password/reset/done/          → Reset email sent
/password/reset/<uidb64>/<token>/ → Reset password form
/password/reset/complete/      → Reset complete

# Admin
/admin/                        → Django admin
```

## Django Admin Configuration

All models are registered with full-featured admin interfaces:

### UserAdmin (`users/admin.py`)
- List: email, full name, role badge (Superadmin/Staff/Usuario), password status, card badge, active status, date joined
- Password status indicator: "Configurada" (green), "Configurada (sin login)" (blue), "Pendiente" (yellow)
- Filters: is_staff, is_superuser, is_active, date_joined
- Search: email, first_name, last_name, username

### MemberCardAdmin (`carnets/admin.py`)
- List: card_number, user name, category badge, status colored, expiry date, photo thumbnail, created_at
- Filters: status, category, issue_date, expiry_date
- Search: card_number, user names, email, uuid
- Actions: Activate, Suspend, Mark as Expired (bulk)
- Fieldsets: Identification, Card Data, Validity, Administration, Photo Token, Audit

### CardVerificationAdmin (`carnets/admin.py`)
- List: card, verified_at, ip_address
- Read-only (verifications are created automatically)
- Date hierarchy by verified_at

### MembershipApplicationAdmin (`admissions/admin.py`)
- List: full_name, email, profession, status colored, CV link, created_at
- Filters: status, created_at, profession
- Actions: Approve (sends notification), Reject

### FeaturedMemberAdmin (`website/admin.py`)
- List: photo thumbnail, full_name, position, profession, active badge, display_order
- Editable: display_order (inline)
- Filters: is_active, created_at

### SentEmailAdmin (`dashboard/admin.py`)
- List: subject, sent_by, recipients_count, success badge, sent_at
- Read-only (emails are sent through dashboard)
- Date hierarchy by sent_at

## Carnets System (Digital Member Cards)

### Application Approval Flow
```
Application PENDING → Admin reviews application
    → Admin clicks "Aprobar y Vincular"
    → User created with unusable password
    → Application status = COMPLETED
    → Single email sent with welcome message + password setup link
    → User configures password via link
    → User can access /mi-portal/
```

**Password Status Tracking:**
- Application list shows password status badge for COMPLETED applications:
  - Green key icon = Password configured
  - Yellow key icon = Password pending
- Application detail shows "Estado de la Cuenta" section with:
  - Password status (Configurada / Pendiente)
  - Last login date
  - "Reenviar Correo" button (only if password not configured)

### Card Generation Flow
```
Application COMPLETED → Admin clicks "Generar Carné" from expediente
    → MemberCard created with status = PENDING_PHOTO
    → Email sent to member with photo upload link
    → Member uploads photo via unique token link
    → Card status = ACTIVE
    → Email sent confirming card is ready
    → Member can view/download card at /mi-portal/carnet/
```

### PDF Generation (`carnets/utils.py`)
- Uses ReportLab for PDF creation
- Card dimensions: 160mm x 100mm (large format)
- **S3 Compatible**: Uses `card.photo.open('rb')` instead of `card.photo.path` for AWS S3 storage compatibility
- Features:
  - Header with white background section for logo visibility
  - Gold accent bars at top and bottom of header
  - Navy subtitle bar with "CARNET DE ASOCIADO" in white
  - Member photo (38mm x 50mm)
  - Name, card number, category
  - Gold bar with ASNC logo (white rounded background for contrast)
  - Issue and expiry dates
  - QR code for verification
  - Information boxes below card
  - Verification section with full URL
  - Footer with contact info

**Photo Loading for S3:**
```python
if card.photo:
    with card.photo.open('rb') as photo_file:
        img = Image.open(photo_file)
        img.load()  # Force load before closing file
```

### QR Code Generation (`carnets/utils.py`)
- Uses qrcode library with PIL
- Encodes verification URL
- Size: 150px, error correction level M

### Key Functions in `carnets/utils.py`:
- `generate_qr_code(data, size)` - Creates QR code image
- `get_verification_url(card)` - Returns full verification URL
- `generate_card_pdf(card)` - Creates PDF with card
- `send_photo_request_email(card)` - Sends email requesting photo
- `send_card_ready_email(card)` - Sends email when card is active

## Access Control

### StaffRequiredMixin
Used in dashboard and admin views to restrict access to staff/superusers only.

```python
class StaffRequiredMixin(UserPassesTestMixin):
    login_url = '/acceso/'

    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect('/mi-portal/')  # Regular users go to member portal
        return super().handle_no_permission()
```

### Portal Access:
- `/portal/` - Staff/Superuser only (admin dashboard)
- `/mi-portal/` - Any authenticated user (member portal)
- `/admin/` - Superuser only (Django admin)

## Email System

### SMTP Configuration
- **Host**: bh8928.banahosting.com (BanaHosting/MailChannels)
- **Port**: 465 (SSL)
- **From**: info@asncol.com
- **Sender Name**: "Asociación Nuclear Colombiana" (using `email.utils.formataddr`)

### Email Sender Formatting
Emails are sent with a proper display name using `formataddr`:
```python
from email.utils import formataddr
from_email = formataddr(('Asociación Nuclear Colombiana', settings.DEFAULT_FROM_EMAIL))
```

### Email Templates
```
templates/emails/
└── base_email.html              # ASNC branded template

admissions/templates/admissions/emails/
├── application_received.html    # Confirmation of application
├── application_approved.html    # Welcome email on approval
├── application_rejected.html    # Rejection notification
└── set_password.html            # Password setup link

carnets/templates/carnets/emails/
├── solicitar_foto.html          # Request photo upload
└── carne_listo.html             # Card ready notification
```

### Email Functions
| Function | Location | Purpose |
|----------|----------|---------|
| `send_application_email()` | admissions/views.py | Confirmation on form submit |
| `send_approval_email()` | admissions/views.py | Welcome + password setup link (unified email) |
| `send_set_password_email()` | admissions/views.py | Password setup link (for resending) |
| `send_rejection_email()` | admissions/views.py | Rejection notification |
| `send_photo_request_email()` | carnets/utils.py | Request card photo |
| `send_card_ready_email()` | carnets/utils.py | Card activation notification |

**Note:** When an application is approved, only ONE email is sent (`send_approval_email`) which includes both the welcome message and the password setup link. The `send_set_password_email` function is kept for resending the password link if needed.

## Environment Variables (.env)

```env
# Core Django
DEBUG=True
SECRET_KEY=<your-secret-key>
ALLOWED_HOSTS=127.0.0.1,localhost

# Site URL for emails (NEW)
SITE_URL=http://127.0.0.1:8000        # Development
# SITE_URL=https://www.asncol.com     # Production

# CSRF (required for production with HTTPS)
CSRF_TRUSTED_ORIGINS=https://asncol.com,https://www.asncol.com

# PostgreSQL Database
DB_NAME=asnc_db
DB_USER=postgres
DB_PASSWORD=<password>
DB_HOST=localhost
DB_PORT=5432

# AWS S3 (Production only, when DEBUG=False)
S3_CLIENT_PREFIX=asnc

# Email SMTP Configuration
EMAIL_HOST=bh8928.banahosting.com
EMAIL_PORT=465
EMAIL_USE_SSL=True
EMAIL_HOST_USER=info@asncol.com
EMAIL_HOST_PASSWORD=<email-password>
DEFAULT_FROM_EMAIL=info@asncol.com
```

## Development Commands

```bash
# Activate virtual environment
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Run development server
python manage.py runserver

# Database migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Collect static files (production)
python manage.py collectstatic

# Django shell
python manage.py shell

# Check for issues
python manage.py check

# Show migration status
python manage.py showmigrations
```

## Key Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| Django | 6.0 | Web framework |
| psycopg2-binary | 2.9.11 | PostgreSQL adapter |
| django-crispy-forms | 2.5 | Form rendering |
| crispy-bootstrap5 | 2025.6 | Bootstrap 5 form pack |
| django-storages | 1.14.6 | S3 storage backend |
| boto3 | 1.42.29 | AWS SDK for S3 |
| python-decouple | 3.8 | Environment variables |
| python-dateutil | 2.9.0 | Date calculations (relativedelta for membership duration) |
| Pillow | 11.1.0 | Image processing |
| qrcode | 8.2 | QR code generation |
| reportlab | 4.4.9 | PDF generation |
| XlsxWriter | 3.2.9 | Styled Excel (.xlsx) export of applications |

## Migration History

### users
- `0001_initial.py` - Creates User model with email as unique USERNAME_FIELD
- `0002_add_profile_fields.py` - Adds phone, profession, current_job, institution, linkedin_url, bio
- `0003_add_user_role.py` - Adds `role` field
- `0004_add_can_edit_news.py` - Adds `can_edit_news`; deprecates NEWS_EDITOR role value

### admissions
- `0001_initial.py` (2025-12-20) - Creates MembershipApplication model
- `0002_add_contribution_statement.py` (2026-01-16) - Adds contribution_statement field
- `0003_alter_membershipapplication_phone.py` (2026-01-24) - Makes phone optional
- `0004_membershipapplication_contactado.py` - Adds `contactado` flag
- `0005_membershipapplication_sector.py` - Adds `sector` field
- `0006`–`0009_alter_membershipapplication_sector.py` - Iterations of the fixed `sector` choices (final list incl. NUCLEAR)

### carnets
- `0001_initial.py` (2026-01-25) - Creates MemberCard and CardVerification models
- `0002_add_photo_token_expiration.py` (2026-01-29) - Adds photo_token_created_at field, changes user on_delete to PROTECT

### website
- `0001_initial.py` (2026-01-17) - Creates FeaturedMember model
- Adds `NewsArticle` model (news/blog) in a later migration
- `0010_event.py` - Creates `Event` (public events)
- `0011_heroslide.py` - Creates `HeroSlide` (homepage carousel)

### dashboard
- `0001_initial.py` (2026-01-25) - Creates SentEmail model

### convocatorias
- `0001_initial.py` - Creates Convocatoria, ConvocatoriaField, Submission, SubmissionFile

### gestion
- `0001_initial.py` (2026-09-11) - Creates Comite, Persona, MiembroComite, Proyecto, Tarea, Nota
- `0002_seed_comites.py` - Data migration seeding the 6 public committees (idempotent, reversible)
- `0003_proyecto_avance.py` - Adds `Proyecto.avance` (reported progress %)
- `0004_solo_usuarios_registrados.py` (2026-09-27) - Drops `Persona`; members/leads/assignees become `User` FKs (data kept only where a persona was linked to an account); simplifies estados, prioridad and roles; removes `Comite.icon/color` and `Proyecto.avance`

**Management command:** `python manage.py cargar_libro_asnc [--dry-run]` loads the committee status from "Libro ASNC.xlsx" (Sept 2026, data normalised inside the command): people, directors/members, projects per committee, external contacts + follow-up tasks for "Comité de Relaciones Estratégicas", creates "Comité Ejecutivo", and deactivates "Comité Financiero" ("Se borra"). Idempotent; safe to re-run.

> Migrations for `capacitaciones` live only on the `aula-virtual` branch.

## Views Summary

### Website App
- `HomeView` (TemplateView) - Public homepage. **While the current Simposio is published and not over, the top is a promo hero of the symposium** (`website/_hero_simposio.html`, `static/css/hero_simposio.css`, `.hsp-`; context from `simposio_promo_context()`: photo nucleus with orbits, date/place/modality, CTA «Inscribirme gratis» → `/simposio/inscripcion/` and «Conocer el simposio» → `/simposio/`, countdown, logos strip). Otherwise (unpublished, or after its last day) the usual hero comes back on its own: `website/_hero_default.html`, saved verbatim on 2026-11-20 — `HeroSlide` carousel on top (or, without visible slides, the classic hero with upcoming events — or the last one — in its box), latest news + Observatorio ENSO
- `enso_data()` - Sirve `website/data/enso.json` (cacheado 24 h) para el tablero de la portada
- `AboutView` (ListView) - About page with FeaturedMembers + comités
- `EventsView` (TemplateView) - Events agenda; `EventDetailView`; `event_ics()` calendar file
- `PrivacyPolicyView` (TemplateView) - Privacy policy
- `PowerPointTemplateView` (TemplateView) - ASNC presentation template
- `NewsListView` / `NewsDetailView` - Public news (blog)

### Admissions App
- `ApplicationCreateView` (CreateView) - Membership form (no sector field)
- `ApplicationSuccessView` (TemplateView) - Confirmation
- `ApplicationListView` (AdminRequiredMixin, ListView) - Paginated, password status indicators, Sector + Contactado columns
- `ApplicationDetailView` (AdminRequiredMixin, DetailView) - User account status + internal management form
- `change_application_status()` - Status change with user creation on COMPLETED
- `update_application_admin()` - Save contactado / sector / admin notes
- `export_applications_csv()` / `export_applications_excel()` - Export all applications (CSV / styled .xlsx)
- `resend_password_email()` - Resend password setup email to users who haven't configured it
- Note: `AdminRequiredMixin` and `admin_required` decorator are defined here (admin-only access).

### Carnets App
- `CardVerificationView` (TemplateView) - Public QR verification page
- `PhotoUploadView` (FormView) - Photo upload (token-based, no login)
- `PhotoUploadSuccessView` (TemplateView) - Photo upload success page
- `MyCardView` (LoginRequiredMixin, TemplateView) - Member's card view
- `MyCardDownloadView` (LoginRequiredMixin, View) - Member's card PDF download
- `GenerateCardView` (StaffRequiredMixin, FormView) - Admin generates card
- `CardListView` (StaffRequiredMixin, ListView) - Dashboard card list with filters
- `CardDetailView` (StaffRequiredMixin, DetailView) - Card detail and actions
- `CardStatsView` (StaffRequiredMixin, TemplateView) - Card statistics dashboard
- `CardSuspendView` (StaffRequiredMixin, FormView) - Suspend a card with reason
- `CardRenewView` (StaffRequiredMixin, FormView) - Renew card expiry date
- `reactivate_card()` - Function view to reactivate suspended card
- `resend_photo_request()` - Function view to resend photo request email

### Members App
- `MemberLoginView` (LoginView) - Member login page
- `MemberDashboardView` (LoginRequiredMixin, TemplateView) - Member home with membership duration
- `MemberCardView` (LoginRequiredMixin, TemplateView) - View my card
- `MemberCardDownloadView` (LoginRequiredMixin, View) - Download PDF
- `MemberProfileView` (LoginRequiredMixin, TemplateView) - View profile with membership info
- `MemberProfileEditView` (LoginRequiredMixin, UpdateView) - Edit profile information
- `MemberPasswordChangeView` (LoginRequiredMixin, PasswordChangeView) - Change password
- `MemberPasswordChangeDoneView` (LoginRequiredMixin, TemplateView) - Password change confirmation

**Helper Functions:**
- `get_membership_duration(user)` - Calculate years/months as member
- `format_duration(years, months)` - Format duration in Spanish

**Forms (`members/forms.py`):**
- `ProfileEditForm` - Form for editing user profile (phone, profession, job, institution, LinkedIn, bio)

### Dashboard App
- `CustomLoginView` (LoginView) - Redirects based on user role
- `DashboardHomeView` (StaffRequiredMixin, TemplateView) - KPIs
- `DirectoryListView` (StaffRequiredMixin, ListView) - Member directory
- `DirectoryDetailView` (StaffRequiredMixin, DetailView) - Member expediente
- `FeaturedMemberListView` - List featured members
- `FeaturedMemberCreateView` - Create new member
- `FeaturedMemberUpdateView` - Edit member
- `FeaturedMemberDeleteView` - Delete confirmation
- `EmailComposeView` (FormView) - Compose and send emails
- `EmailHistoryView` (ListView) - Email history
- `EmailDetailView` (DetailView) - Email detail
- `NewsListView` / `NewsCreateView` / `NewsUpdateView` / `NewsDeleteView` (NewsEditorRequiredMixin) - News CRUD
- `UserListView` / `UserDetailView` / `UserRoleUpdateView` (AdminRequiredMixin) - User & role management

### Convocatorias App
- Public: `PublicConvocatoriaListView`, `PublicConvocatoriaDetailView` (renders dynamic form + saves submission), `PublicConvocatoriaSuccessView`
- Admin (`AdminRequiredMixin`): Convocatoria CRUD, `ConvocatoriaFieldsView` (manage dynamic fields), submissions list/detail, `ConvocatoriaSubmissionExportView` (CSV)

### Gestion App (Gestión de comités, superadmin only)
- `WorkspaceView` - The single screen (rail + selected committee with project cards, horizon-grouped tasks, aside; or the overview). Helpers `agrupar_por_horizonte()`, `proyectos_con_avance()`
- `comite_guardar()` (create/update) / `comite_eliminar()`
- `miembro_agregar()` / `miembro_rol()` / `miembro_quitar()` - registered users only
- `proyecto_guardar()` / `proyecto_estado()` / `proyecto_eliminar()`
- `tarea_rapida()` (composer: title, project, assignee, date, high priority) / `tarea_guardar()` / `tarea_estado()` / `tarea_eliminar()`
- `nota_agregar()` / `nota_eliminar()`
- Tests: `gestion/tests.py` (access + flows). Run with a SQLite settings override if PostgreSQL is not reachable locally.

### Capacitaciones App (on `aula-virtual` branch only)
- Public certificate verification, virtual classroom (dashboard, programa/clase detail, quizzes, certificates), admin CRUD for programs/modules/classes/participants/enrollments/quizzes/attendance/certificates. See the branch for details.

## Template Files

```
templates/
├── base.html
├── robots.txt
├── 400.html, 403.html, 403_csrf.html, 404.html, 500.html
└── emails/
    └── base_email.html

website/templates/website/
├── home.html
├── about.html
└── events.html

admissions/templates/admissions/
├── application_form.html
├── application_success.html
└── emails/
    ├── application_received.html
    ├── application_approved.html
    ├── application_rejected.html
    └── set_password.html

carnets/templates/carnets/
├── verificar.html                   # Public verification page
├── subir_foto.html                  # Photo upload form (handles token_used and token_expired states)
├── subir_foto_exito.html            # Upload success
├── mi_carne.html                    # Member's card view
├── dashboard/                       # Admin dashboard (Mobile Responsive)
│   ├── list.html                    # Card list with filters
│   ├── detail.html                  # Card detail view
│   ├── generar_carne.html           # Generate new card form
│   ├── estadisticas.html            # Card statistics
│   ├── suspender.html               # Suspend card form
│   └── renovar.html                 # Renew card form
└── emails/
    ├── solicitar_foto.html
    └── carne_listo.html

members/templates/members/           # Mobile Responsive
├── base_members.html                # Member portal base (hamburger menu, sidebar toggle)
├── login.html                       # Member login page
├── dashboard.html                   # Member home (with membership duration)
├── card.html                        # View my card (responsive card preview)
├── profile.html                     # My profile (with completion indicator)
├── profile_edit.html                # Edit profile form
├── password_change.html             # Change password form
└── password_change_done.html        # Password change success

dashboard/templates/dashboard/       # Mobile Responsive
├── base_dashboard.html              # Hamburger menu, sidebar toggle, overlay
├── login.html
├── home.html                        # Responsive KPI cards
├── application_list.html            # Hidden columns, compact badges, password status indicators
├── application_detail.html          # Stacked buttons, user account status section
├── password_set.html
├── password_set_done.html
├── directory/
│   ├── list.html                    # Simplified table for mobile
│   └── detail.html
├── featured_members/
│   ├── list.html                    # Hidden columns on mobile
│   ├── form.html
│   └── confirm_delete.html
└── emails/
    ├── compose.html
    ├── history.html                 # Compact email list
    └── detail.html
```

## Member Portal Sidebar Structure

```
MI PORTAL
├── Inicio (dashboard)
├── Mi Carnet (card)
└── Mi Perfil (profile)

CUENTA
├── Cambiar Contraseña (password_change)
└── Cerrar Sesión (logout)
```

## Dashboard Sidebar Structure

```
PRINCIPAL
├── Dashboard (dashboard_home)

GESTIÓN DE ASOCIADOS
├── Solicitudes (application_list)
├── Carnés Digitales (carnets:card_list)
├── Directorio Oficial (directory_list)
├── Convocatorias (convocatorias_admin:list)
├── Simposio (simposio_admin:list) — rama `simposio`, solo admins
└── Usuarios (user_list)

CONTENIDO WEB
├── Asociados Destacados (featured_member_list)
├── Noticias (news_list)
├── Slides del inicio (slide_list) — news editors and admins
└── Eventos (event_list) — only if user.is_superuser

COMUNICACIONES
└── Correos (email_history)

ADMINISTRACIÓN
├── Pagos y Cartera (placeholder)
└── Configuración (placeholder)

GESTIÓN INTERNA (only if user.is_superuser)
└── Gestión de comités (gestion:workspace) — badge with overdue tasks (`gestion_vencidas` from context processor)
```

> On the `aula-virtual` branch the sidebar also shows "Capacitaciones" and "Aula Virtual" links (not present on `main`).

## Custom Template Tags

### dashboard_extras (`dashboard/templatetags/dashboard_extras.py`)

| Filter | Usage | Purpose |
|--------|-------|---------|
| `get_item` | `{{ dict\|get_item:key }}` | Access dictionary items with variable keys |

**Usage Example:**
```django
{% load dashboard_extras %}
{% with status=password_status|get_item:app.pk %}
    {{ status.has_password }}
{% endwith %}
```

## Code Conventions

### Python/Django
- Use Spanish for user-facing content (labels, messages, templates)
- Use English for code (variable names, comments, docstrings)
- Follow Django conventions for model/view naming
- Use Class-Based Views for complex logic
- Use `StaffRequiredMixin` for admin-only views
- Use `LoginRequiredMixin` for member-only views
- Forms use `crispy_forms` with Bootstrap 5
- Use `mark_safe()` for static HTML in admin (Django 6.0 requirement)
- Use `format_html()` only when formatting dynamic content
- Use `transaction.atomic()` with `select_for_update()` for concurrent operations
- Use Python's `logging` module for error tracking (logger per module)

### CSS Variables
```css
--asnc-navy: #1B2A41
--asnc-blue: #213a5c
--asnc-gold: #f4c343
--asnc-bg: #F5F7FA
--sidebar-width: 280px (desktop), 240px (tablet)
```

### Responsive Design (Mobile-First)
Both portals (member and admin) are fully responsive with the following breakpoints:

**Breakpoints:**
- Desktop: > 992px (full sidebar visible)
- Tablet: 768px - 992px (reduced sidebar width)
- Mobile: < 768px (hamburger menu, collapsible sidebar)
- Small phones: < 400px (compact padding)

**Mobile Features:**
- Fixed header with hamburger menu button
- Sidebar slides in from left with overlay
- Auto-close sidebar when clicking links
- Tables with hidden columns (d-none d-md-table-cell)
- Compact badges and buttons on small screens
- Stacked cards instead of horizontal layouts
- Simplified pagination (arrows instead of text)

**Member Profile Page Layout (`profile.html`):**
The profile page uses a two-column layout with flexbox for equal heights:
- **Left Column (col-lg-8)**: Main profile card with all user information
  - Header with avatar initials and profession badge
  - Profile completion alert (if < 100%)
  - Personal Information section
  - Professional Information section
  - Membership section (with duration)
  - Security section (dates)
  - Action buttons (Edit Profile, Change Password)
- **Right Column (col-lg-4)**: Two equal-height cards using `flex-grow-1`
  - **Profile Completion Card**: Gradient header, circular progress with gradient stroke, dynamic status badges (Completo/Casi listo/Buen avance/En progreso)
  - **Member Card Summary**: Mini card preview with status and expiry

**Responsive Templates:**
```
members/templates/members/
├── base_members.html        # Mobile header, sidebar toggle, overlay
├── dashboard.html           # 2-column grid on mobile
├── card.html                # Responsive card preview
└── profile.html             # Two-column layout with equal-height cards

dashboard/templates/dashboard/
├── base_dashboard.html      # Mobile header, sidebar toggle, overlay
├── home.html                # Responsive KPI cards
├── application_list.html    # Hidden columns, compact badges
├── application_detail.html  # Stacked decision buttons
├── directory/list.html      # Simplified table
├── emails/history.html      # Compact email list
└── featured_members/list.html # Hidden columns on mobile
```

## Simposio (`simposio/`, rama `simposio`)

Landing + inscripción + asistencia con QR + certificado para el simposio nuclear (≈250 asistentes, gratuito). Vive en el mismo proyecto y base de datos, bajo la ruta `/simposio/` (no subdominio). **Se desarrolla en la rama `simposio`** (aún sin fusionar a `main`).

**Modelos (`simposio/models.py`):**
- **Simposio**: una fila por edición; `/simposio/` sirve siempre `Simposio.objects.actual()` (la vigente más reciente). Campos editables desde el portal: `title`, `tagline`, `description`, `starts_on`/`ends_on`, `schedule_text`, `venue`/`address`/`city`, `agenda` (texto: una línea `hora | actividad | ponente`; una línea sin `|` es encabezado → `agenda_items`), `capacity` (250), `is_published` (sin publicar = vista previa solo para admins, 404 para el resto), `registration_open`, `certificates_enabled`, `certificate_min_days`, `certificate_hours`, `signer_name`/`signer_role`. Propiedades `seats_left`, `is_full`, `has_ended`, `accepts_registrations`. La migración `0002_seed_simposio` crea la primera edición **sin publicar**.
- **Inscripcion**: `uuid` (es el código de la entrada), datos personales (`document_type`/`document_number` salen en el certificado), `attendee_type`, `status` CONFIRMED|CANCELLED, `confirmation_sent_at`, `certificate_sent_at`. Único por (`simposio`, `email`); el correo se guarda en minúsculas. `code` = primeros 8 caracteres del UUID. `can_get_certificate` = certificados habilitados + confirmada + días asistidos ≥ mínimo.
- **Asistencia**: una fila por inscripción y día (`unique`), `method` QR|MANUAL, `checked_in_by`.

**Modalidad (desde 2026-11-17):** el formulario ya no pide documento; pide `modality` PRESENCIAL | VIRTUAL. Presencial → correo con la entrada y el QR. Virtual → correo «inscripción virtual completa» (la conexión se enviará después), sin QR. Ambos llevan `simposio.ics` adjunto (un evento por día, `Simposio.sessions` sale de las horas de la agenda) y enlaces de Google Calendar por día (`utils.google_calendar_links`); la entrada tiene `/simposio/entrada/<uuid>/calendario.ics`. **El cupo (`capacity`) cuenta solo presenciales**: al llenarse se deshabilita la opción presencial y se sigue aceptando virtual. `document_type`/`document_number` quedan opcionales (el certificado omite la línea si no hay documento). Portal: filtro y contadores por modalidad (cinco cifras arriba de la lista: total de inscritos confirmados, presenciales/cupo, virtuales, ingresaron hoy, asistieron al menos un día); el Excel trae la columna Modalidad.

**Lista de espera presencial (desde 2026-11-27, migración `0029`):** `Inscripcion.Status.WAITLIST`. Cuando el cupo presencial está lleno **o ya hay alguien esperando** (`Simposio.in_person_waitlisted`, para que un cupo que se libere sea del primero de la fila y no de quien llene el formulario después), la opción presencial del formulario pasa a «Presencial · lista de espera» y la inscripción se guarda en espera: no ocupa cupo, no tiene QR (`entrada_qr` da 404, `check_in` responde `waitlist`) ni certificado, y recibe el correo `emails/lista_espera.html` con su lugar (`waitlist_position`, por orden de inscripción). Virtual sigue entrando directo. En el portal: «N en espera» en la cifra de presenciales, filtro «Lista de espera» (ordenado por fila), etiqueta «En espera · n.º N», y una franja con el botón «Dar cupo a las siguientes» cuando hay cupos libres (`dar_cupos_siguientes`, hasta 25 por clic) o «Dar cupo y enviar la entrada» por persona (`dar_cupo`); ambos usan `utils.give_seats()` (bloquea la fila del simposio, no pasa del cupo) y envían la entrada con el texto «Se liberó un cupo» (`send_confirmation_email(from_waitlist=True)`). Los cupos se liberan cancelando una inscripción presencial o subiendo `capacity`; **no se asignan solos**. Restablecer una cancelada presencial sin cupo libre la devuelve a la fila.

**Confirmación de asistencia presencial (desde 2026-11-30, migración `0035`):** ronda previa al evento para saber quién va de verdad y pasar los cupos que sobren a la lista de espera. Campos `Inscripcion.rsvp_sent_at`, `rsvp_answer` (YES | VIRTUAL | NO) y `rsvp_answered_at`; solo aplica a quienes ocupan cupo (`holds_seat`: confirmada y presencial; `Simposio.seat_holders`, `Simposio.rsvp_pending`). Desde la franja «Confirmación de asistencia presencial» del portal se envía el correo `emails/confirmar_asistencia.html` **de 25 en 25** (`pedir_confirmaciones`; `kind=recordatorio` lo reenvía a quienes llevan más de 12 h sin responder, `RSVP_REMINDER_HOURS`). El correo lleva a `/simposio/entrada/<uuid>/asistencia/` (`ConfirmarAsistenciaView`): **solo responde con POST** (los antivirus de correo abren los enlaces), con tres opciones: «Sí, confirmo» (conserva el cupo), «lo sigo virtual» (pasa a modalidad virtual, libera el cupo y recibe el correo virtual) y «No podré asistir» (cancela y libera el cupo). En el portal: cuatro cifras enlazadas a sus filtros (confirmaron / sin responder / sin pedir / no asistirán), la respuesta bajo la etiqueta de cada fila, acciones por persona («Pedirle que confirme asistencia», «Marcar que confirmó asistencia» para respuestas por teléfono o WhatsApp) y el botón rojo «Dar de baja a quienes no respondieron» (`liberar_sin_confirmar` → `utils.release_unconfirmed_seats`, hasta 25 por clic, pide confirmación en pantalla): cancela a quienes se les pidió y no respondieron (nunca a quien no se le ha pedido ni a quien ya registró asistencia) y les envía `emails/cupo_liberado.html`, desde donde todavía pueden pasarse a virtual. Los cupos liberados **no se asignan solos**: se dan con el botón de la lista de espera. El Excel trae la columna «Confirmó asistencia».

**Enlace de conexión virtual (desde 2026-12-03, migración `0039`):** `Simposio.virtual_url` y `virtual_details` (teléfono, PIN, horario) se guardan en la configuración (grupo «Conexión virtual»); guardarlos no envía nada. La franja «Conexión virtual» de la lista envía el correo `emails/conexion_virtual.html` a los virtuales confirmados **de 25 en 25** (`enviar_conexion` → `utils.send_virtual_link_emails`, marca `Inscripcion.virtual_link_sent_at`); cuando todos lo tienen, el botón pasa a «Enviarlo de nuevo a todos» (`kind=todos`, p. ej. si cambia el enlace). Con el enlace guardado, la página de la inscripción virtual lo muestra y quien se inscriba virtual (o pase a virtual) lo recibe en su correo de confirmación.

**Flujo:** formulario público (honeypot + token firmado con tiempo mínimo de 3 s + límite de 20 envíos/hora por IP, alto a propósito porque una universidad comparte IP) → se bloquea la fila del simposio (`select_for_update`) para no pasarse del cupo → correo de confirmación con el QR (imagen enlazada a `/simposio/entrada/<uuid>/qr.png` + PNG adjunto) → página de la entrada. Si el correo ya estaba inscrito **no se muestra la entrada en pantalla**: solo se reenvía a ese correo (máx. una vez cada 10 min). El QR codifica `/portal/simposio/checkin/<uuid>/`: lo lee el escáner del portal (`escanear.html`, `BarcodeDetector` nativo o jsQR desde jsDelivr) o la cámara del celular (abre la página de check-in, que solo registra con POST). `utils.check_in()` rechaza inscripciones canceladas y días fuera de las fechas del simposio. Al terminar: se activan los certificados en la configuración, cada asistente lo descarga desde su entrada y el aviso por correo se envía **en lotes de 25** desde la lista (`send_certificate_emails`, por los límites del SMTP y el timeout de gunicorn). El certificado (ReportLab, A4 horizontal) lleva un QR a la verificación pública.

**Detalles que no son obvios:**
- `SecurityHeadersMiddleware` solo permite la cámara (`Permissions-Policy: camera=(self)`) en `/portal/simposio/escanear/`.
- El escáner toma el token CSRF de la plantilla, no de la cookie (`CSRF_COOKIE_HTTPONLY=True` en producción).
- Acceso: gestión (lista, configuración, Excel, certificados, acciones) → `AdminRequiredMixin`/`admin_required`; escanear y check-in → cualquier usuario staff.
- **Página independiente**: las páginas públicas extienden `simposio/base_simposio.html` (barra propia con los logos ASNC + Universidad del Atlántico, anclas y pie «Organizan»), no `base.html`. Estilos en `static/css/simposio.css` (`.sp-`; identidad del brochure: navy, dorado, Outfit) e imágenes en `static/images/simposio/` → **correr `collectstatic` al desplegar**. Portal: `.spp-`. La landing aún **no está en el menú público ni en el sitemap**, pero la portada la promociona con su propio hero mientras esté publicada y por realizarse (ver `HomeView`).
- **Landing** (`landing.html`, rediseñada el 2026-11-17): hero con la foto de la Ventana al Mundo de Barranquilla que entregó el usuario (`barranquilla-ventana.jpg`, armada con cielo extra arriba para que el monumento entero quepa en el círculo; el bloque `photo_credit` del pie queda disponible por si una foto futura exige crédito; la foto anterior era de Cartagena) dentro de un círculo («núcleo») rodeado por dos órbitas SVG con electrones y un sello giratorio «Entrada gratuita»; debajo, los datos del evento con forma de entrada (`.sp-pass`: fecha en dorado, lugar, modalidad y cuenta regresiva); logos; «¿Por qué en el Caribe?» con la foto de la central de Angra, Brasil (`central-angra.jpg`, Wikimedia Commons, Mike Peel, CC BY-SA 4.0: crédito en el pie, bloque `photo_credit`); por qué (texto + «Un punto de encuentro entre» academia/industria/gobierno/sociedad) junto a un panel oscuro «El simposio en cifras» (`agenda_stats`: cupo grande, días, conferencias, paneles y botón «Reservar mi cupo») + Caribe; objetivos y público; agenda con selector de día a la izquierda (`agenda_days`, con `weekday`/`day`/`rest`) y cada actividad como línea de tiempo con el **avatar circular de cada ponente**; conferencistas (retratos circulares); sede + «Así participas»; aliados; preguntas; cierre. En celular hay una barra fija inferior de inscripción (`.sp-dock`). Los textos de objetivos, público, aliados, pasos y preguntas están en la plantilla; el resto sale del modelo.
- **Ponentes y fotos**: salen de la tercera columna de cada línea de la agenda. Charla: `Nombre, Organización`. Panel: `Ana y Luis (Org), Marta (Otra) y Juan (Org, virtual)`. Las charlas de aliados nombran una organización y no generan personas. `Simposio._agenda_people()` arma `item.people` (`name`, `org`, `initials`, `photo`) y `Simposio.speakers` lista a todos una sola vez. **La foto es un archivo estático** en `static/images/simposio/ponentes/<slug-del-nombre>.jpg` (también .jpeg/.png/.webp; `slugify`, p. ej. `dario-cruz.jpg`); sin archivo se muestran las iniciales (`_avatar.html`). Hay un `LEEME.txt` en esa carpeta con los nombres esperados. Foto nueva → `collectstatic`.
- **Movimiento** (`static/js/simposio.js`, solo en la landing): GSAP 3.15.1 (ScrollTrigger, SplitText, MotionPathPlugin) y Lenis 1.3.27 desde jsDelivr (permitido por la CSP). Todo funciona sin las librerías y se desactiva con `prefers-reduced-motion`. La clase `sp-anim` en `<html>` oculta las piezas del hero hasta que arranca la entrada (se quita sola a los 2,5 s si GSAP no carga). React Bits no se instaló (el proyecto no usa React); el sello de texto circular y el conteo de cifras son versiones propias de esos efectos.
- Una organización terminada en «, virtual» (p. ej. `Darío Cruz, Executive Officer de Fusenet, virtual`) marca la participación como virtual (`person.virtual`, etiqueta «Virtual»). `0030_daniel_virtual_dario_executive_officer`: Daniel Herrera da su conferencia del jueves de forma virtual y Darío Cruz pasa de «CEO» a «Executive Officer de Fusenet». `0031_ricardo_munoz_y_cambio_ian_r1`: la apertura del jueves (8:30) es «Presente y futuro de la protección radiológica en la era nuclear de Colombia» con Ricardo Muñoz Ibáñez (Físico médico de la Clínica Bonnadona Prevenir); Luis Eduardo Jaimes y la conferencia del IAN-R1 intercambian lugar: la del Niño pasa al jueves 10:35 y la del IAN-R1, con Mauricio López (Coordinador del reactor IAN-R1, SGC), al viernes 8:55. `0032_luis_eduardo_vicepresidente`: Luis Eduardo Jaimes figura como «Vicepresidente Junta Directiva AsNC» (conferencia y Panel 1). `0033_cargos_win_uatlantico_y_herling_gonzalez`: «WiN Colombia» pasa a «Women in Nuclear Colombia» (Karen Ibarra, Laura Forero), las profesoras de la Universidad del Atlántico llevan «Docente e investigadora Universidad del Atlántico» y Herling se apellida Gonzalez (foto `herling-gonzalez.jpg`). `0034_mauricio_lopez_perfil` (de «Perfil ML2026.docx»): la conferencia del viernes 8:55 se titula «Impacto del Reactor Nuclear de Investigación en la construcción del camino de la nucleoelectricidad» y Mauricio López figura como «Coordinador del Grupo de Trabajo Reactor Nuclear, Servicio Geológico Colombiano» (foto `mauricio-lopez.jpg`, recortada del perfil). `0036_fanny_guerrero_creg` (2026-12-01): Fanny Guerrero Maya (Experta Comisionada de la CREG) da de forma virtual el jueves a las 11:00 «La visión de la CREG frente a la llegada de la nucleoelectricidad a Colombia» (título puesto por nosotros, a falta del oficial; foto `fanny-guerrero-maya.jpg`); para abrirle espacio sin tocar el almuerzo, INI se adelanta a las 10:35, Daniel Herrera va a las 11:35 y la conferencia de Luis Eduardo Jaimes pasa al viernes a las 10:25, con lo que Darío Cruz (11:00), el Panel 2 (11:35) y la clausura (12:55 – 13:10) se corren 35 min. `0037_juan_pablo_parra_panel_1` (2026-12-01): el cupo abierto del Panel 1 lo ocupa Juan Pablo Parra (Coordinador de Asuntos Nucleares del Ministerio de Minas y Energía; foto `juan-pablo-parra.jpg`). `0038_firma_declaracion_de_barranquilla` (2026-12-02): la clausura del viernes pasa a «Clausura y firma de la Declaración de Barranquilla». Una cuarta columna «| Aliado» marca la charla de un aliado que nombra a su ponente (sale con avatar y en Conferencistas). Un tramo tras «;» que empieza por «Modera:» es el moderador (`person.moderator`), p. ej. `…; Modera: Santiago Caicedo (Vicepresidente Ejecutivo AsNC)`. La línea «del Caribe colombiano» del hero y los logos están en la plantilla: patrocinadores principales ACIEM y el Consejo Profesional Nacional de Ingenierías Eléctrica, Mecánica y Profesiones Afines (`consejo-ingenierias.png`); aliados institucionales INI y Segrad (logo + texto «Segrad S.A.S.», `.sp-lockup`).
- Migraciones: `0005_dario_cruz_virtual`, `0006_ponentes_cargos` y `0007_daniel_herrera_cargo`, `0008_charla_aliado_viernes`, `0010_ponente_por_confirmar`, `0011_carlos_vega_segrad`, `0012_upme_director_mayuscula`, `0013_mauricio_penaloza_ini`, `0014_carlos_vega_gerente`, `0015_herling_comite_cientifico`, `0016_christian_moreno_cargo`, `0019_jaimes_y_caicedo_cargos` (nombres completos, cargos y moderador del Panel 1 en la agenda), `0003_portada` (campos de portada) y `0004_contenido_2026` (carga título, fechas 3 y 4 de diciembre de 2026, sede y la agenda tentativa v4 en la edición sembrada, solo si nadie la editó).
- La carpeta `simposio/` contiene además material de referencia del evento (brochures PDF, `img/`, `simposio.html`…) que **no es código** de la app.
- **Orden de Conferencistas**: la cuadrícula usa `Simposio.speakers_grid`: primero los de `Simposio.SPEAKERS_FIRST` (slugs, en ese orden: Fragozo, Fanny Guerrero, Cárdenas, Juan Pablo Parra, Mauricio López, Cruz, Ibarra, Montaña, Caicedo, los gerentes de INI y SEGRAD, Jaimes), al final los de `SPEAKERS_LAST` (Adriana Rincón y Lourdes Meriño, Universidad del Atlántico) y en medio el resto, mezclado al azar en cada carga. Un ponente nuevo que deba ir en un lugar fijo se agrega a esa tupla.
- Pruebas: `simposio/tests.py` (69). Un ponente «Por confirmar» se muestra como texto, sin avatar ni ficha en Conferencistas. Un nombre terminado en «*» (p. ej. `Carlos Cárdenas* (…)` en el Panel 1, migración `0017_carlos_cardenas_por_confirmar`) marca una participación por confirmar: sale con asterisco en la agenda y bajo la agenda aparece «* Por confirmar.»; la tarjeta de Conferencistas no lo indica (`person.tentative`, `Simposio.has_tentative`). `0018_sgc_apertura_e_ian_r1`: apertura del jueves con Jimmy Alejandro Muñoz* (Director de Asuntos Nucleares, SGC) y Andrea Sánchez (SGC, IAN-R1) en el espacio de Daniel Herrera; ambos títulos son provisionales. `0020_daniel_herrera_vuelve`: Daniel Herrera vuelve el jueves en la charla de 20 min de las 11:30 (antes «Charla de aliado institucional» sin aliado), con su título anterior; `0022_daniel_herrera_titulo` lo cambia a «El Nuevo Mapa de la Nucleoelectricidad en el Siglo XXI». `0025_conferencias`: «charla(s)» pasa a «conferencia(s)» en la página, el portal, el PDF y la agenda guardada. `0028_ian_r1_por_confirmar`: la conferencia del IAN-R1 pasa a ponente «Por confirmar». `0027_ini_instrumentacion_nuclear`: la conferencia de aliado de Mauricio Peñaloza (INI, jueves 11:10) se titula «Instrumentación Nuclear». `0026_sgc_sin_ponentes`: salen Jimmy Alejandro Muñoz y Andrea Sánchez; la apertura del jueves queda «Por definir | Por definir» y la conferencia del IAN-R1 conserva su título con «Participante delegado del Servicio Geológico Colombiano» (un ponente que empieza por «Participante delegado»/«Delegado» se muestra como texto, sin avatar ni ficha). `0024_panel_1_cupo_por_confirmar`: el Panel 1 tiene un cupo abierto; dentro de una lista de personas «Por confirmar» es un lugar libre (`person.placeholder`): la web lo muestra con un avatar vacío (`.sp-av--open`), no sale en Conferencistas y el PDF de la agenda lo omite. `0023_carlos_cardenas_panel_2`: Carlos Cárdenas sale del Panel 1 (jueves) y entra al Panel 2 (viernes), presencial y confirmado. `0021_luis_eduardo_viernes`: Luis Eduardo Jaimes da el viernes a las 8:55 «Relación del fenómeno del Niño y la energía nuclear en la seguridad energética de Colombia»; el café y todo lo que sigue se corre 35 min (la clausura queda 12:20 – 12:35).

**Rutas:**
```
/simposio/                                   → Landing (LandingView)
/simposio/inscripcion/ , /inscripcion/gracias/ → Formulario y confirmación
/simposio/entrada/<uuid>/ , /qr.png          → Entrada con QR / imagen del QR
/simposio/entrada/<uuid>/asistencia/         → Confirmar asistencia presencial (sí / virtual / no; solo POST responde)
/simposio/certificado/<uuid>/                → Certificado PDF
/simposio/certificado/<uuid>/verificar/      → Verificación pública del certificado
/portal/simposio/                            → Inscritos (KPIs, búsqueda, filtros, acciones)
/portal/simposio/configuracion/              → Editar la edición
/portal/simposio/exportar/excel/             → Excel (respeta los filtros)
/portal/simposio/certificados/enviar/        → Enviar el siguiente lote de 25 (POST)
/portal/simposio/escanear/ , /checkin/ (POST JSON) , /checkin/<uuid>/ → Asistencia en la puerta
/portal/simposio/inscripciones/<id>/asistencia/ , /asistencia/quitar/ , /estado/ , /reenviar/ , /dar-cupo/ (POST)
/portal/simposio/lista-de-espera/dar-cupos/  → Dar los cupos libres a los primeros de la fila (POST)
/portal/simposio/correos/                    → Correos de un grupo (presenciales con cupo, virtuales, lista de espera, todos) para copiar y pegar; ?grupo=
/portal/simposio/conexion/enviar/            → Enviar el enlace de conexión al siguiente lote de virtuales (POST; kind=todos)
/portal/simposio/confirmacion/pedir/         → Enviar el siguiente lote de correos «confirma tu asistencia» (POST; kind=recordatorio)
/portal/simposio/confirmacion/liberar/       → Dar de baja a quienes no respondieron (POST, lotes de 25)
/portal/simposio/inscripciones/<id>/confirmacion/pedir/ , /confirmacion/marcar/ (POST)
```

## Observatorio ENSO (Fenómeno del Niño)

Sección tipo tablero de BI en la portada, **justo debajo del hero** (`id="enso"` en `website/templates/website/home.html`). Muestra la serie histórica del ONI, los episodios de El Niño / La Niña y los resultados del análisis estadístico.

**Flujo de datos:** el script `scripts/generar_datos_enso.py` lee la tabla ONI de la NOAA (columnas SEAS/YR/TOTAL/ANOM; acepta el `oni.ascii.txt` que publica la NOAA en https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt o el Excel equivalente; última carga 2026-10-01: 919 temporadas, 1950 a JJA 2026) y escribe `website/data/enso.json` (~53 KB). El JSON se versiona; la vista `enso_data` lo sirve en `/datos/enso.json` desde el mismo dominio (no como estático, para no depender de CORS en S3) y lo cachea 24 h. El tablero lo carga con `fetch` diferido cuando la sección entra en pantalla.

**El script no es un management command a propósito:** necesita numpy/scipy/pandas/openpyxl, que no están en `requirements.txt`. Solo se ejecuta en desarrollo cuando hay datos nuevos:

```bash
python3 scripts/generar_datos_enso.py \
    --input oni.ascii.txt \
    --output website/data/enso.json
```

**Qué calcula:**
- **Episodios**: rachas de ≥5 temporadas solapadas con |ONI| ≥ 0,5 (criterio operativo NOAA), clasificadas por pico en débil / moderado / fuerte / muy fuerte.
- **Caracterización**: ventanas deslizantes de 36 meses (paso 1 mes, 884 ventanas) con variables de tiempo, Welch y STFT. Cada ventana se etiqueta con **la fase de su mes final**.
- **Selección**: Kruskal-Wallis + FDR de Benjamini-Hochberg al 5 %, y descarte de variables con |r| ≥ 0,90.
- **Capacidad predictiva**: regresión logística multinomial (implementada con numpy, sin sklearn) entrenada con el 70 % más antiguo y evaluada sobre los años posteriores, para horizontes de 0 a 12 meses, siempre contra una línea base de clase mayoritaria.

**Dos correcciones sobre el pipeline original** (`fenomeno_nino/oni_pipeline_fixed.py`), documentadas porque cambian los resultados:
1. Su lectura "robusta" aplanaba las columnas YR, TOTAL y ANOM en una sola serie, así que analizaba valores que mezclaban años (1950), temperatura (24,7 °C) y anomalía (−1,53). Se comprueba en sus propios resultados: `iqr = 1950,465`. Aquí se usa solo la columna ANOM.
2. Etiquetar la ventana completa con la regla de racha degeneraba a 36 meses (79 % de ventanas en la clase Nino y La Niña casi ausente). Se etiqueta por la fase del mes final, lo que da tres clases equilibradas.

**Frontend:** en la portada solo se ve un **marco compacto** tipo visual de BI (`.enso-frame`, `id="ensoBoard"`): lectura del último dato con una escala La Niña–neutral–El Niño, tres cifras y la serie ONI completa. Los botones `[data-enso-open]` abren el **tablero completo en un `<dialog>` nativo** (`#ensoDialog`, `showModal()`): filtros de rango, una franja de tres cifras, la gráfica ONI, una sección de tres columnas **¿Qué? | ¿Dónde? | ¿Cuándo?** (`.enso-questions`; contenido pendiente: se escribe dentro de cada `.enso-q-body` y el aviso "Por completar" desaparece solo), una tarjeta **Modelo de pronóstico** (`.enso-forecast`) con cuatro figuras estáticas en `static/images/enso/` (validación, pronóstico a 6 meses, pronóstico por temporadas y serie RONI; hay que correr `collectstatic` al desplegar) y el panel de metodología. Las tarjetas de episodios, pronóstico y modelo (variables / correlación / PCA) se retiraron del tablero el 2026-10-01; `enso.json` conserva esos resultados (`modelo`, `pronostico`) aunque la página ya no los muestra. Se usa `<dialog>` porque va a la capa superior del navegador y no lo rompe el `transform` de `[data-animate]`. El tablero se arma al abrirlo por primera vez (los SVG ocultos miden 0). SVG dibujado a mano en JavaScript (sin librería de gráficas; `drawBars()` sirve a la vista compacta y al tablero), redibujado al cambiar el tamaño. La gráfica ONI marca una línea de El Niño en +1,0 °C y otra de Súper Niño en +2,0 °C (`NINO_LINE`, `SUPER_LINE`), rotula los Súper Niños (episodios con pico ≥ +2,0, derivados de los datos) y señala el último dato con su año; bajo la gráfica del tablero se listan sus fechas. Estilos bajo el prefijo `.enso-`. Los textos generados por JS están solo en español.

## SEO Configuration

### Sitemap (`website/sitemaps.py`)
The sitemap includes the following pages with priorities:

| Page | Priority | Change Frequency |
|------|----------|------------------|
| home | 1.0 | weekly |
| application_create | 0.9 | weekly |
| about | 0.8 | weekly |
| events | 0.7 | weekly |

### Google Analytics
Google Analytics 4 is integrated via gtag.js in `base.html`:
- **Tracking ID**: G-1H2FNJ5PB8
- Loaded asynchronously in the `<head>` section

### Favicon
The favicon is configured in `config/urls.py` to redirect `/favicon.ico` to the S3 static URL using `settings.STATIC_URL`.

## Security Notes

- CSRF protection enabled on all forms
- CSRF_TRUSTED_ORIGINS configured for production HTTPS
- Custom error pages don't expose sensitive information
- Sensitive data in `.env` file (not committed)
- Protected views use Django's authentication mixins
- Photo upload uses unique UUID tokens (not user auth)
- Photo upload tokens expire after 72 hours
- robots.txt blocks admin, portal, and media paths
- Email recipients sent via BCC for privacy
- Password reset tokens with expiration

## Data Integrity & Race Condition Protection

The system uses atomic transactions and row-level locking to prevent race conditions:

### Card Number Generation (`carnets/models.py`)
```python
@classmethod
def generate_card_number(cls):
    with transaction.atomic():
        last_card = cls.objects.select_for_update().filter(
            card_number__startswith=prefix
        ).order_by('-card_number').first()
        # ... generates unique sequential number
```

### User Creation (`admissions/views.py`)
```python
def create_user_from_application(application):
    try:
        with transaction.atomic():
            user = User.objects.filter(email=application.email).first()
            if user:
                return user
            # ... create new user
    except IntegrityError:
        # Race condition: return existing user
        return User.objects.get(email=application.email)
```

### Application Approval (`admissions/views.py`)
```python
def change_application_status(request, pk, status):
    with transaction.atomic():
        application = MembershipApplication.objects.select_for_update().get(pk=pk)
        # ... create user and update status atomically
    # Email sent OUTSIDE transaction (won't rollback on email failure)
```

### Photo Upload (`carnets/views.py`)
```python
def form_valid(self, form):
    with transaction.atomic():
        card = MemberCard.objects.select_for_update().get(pk=self.card.pk)
        if card.photo_token_used:
            return render(...)  # Already used
        card.photo = form.cleaned_data['photo']
        card.photo_token_used = True
        card.status = MemberCard.Status.ACTIVE
        card.save()
```

### Cascade Delete Protection
- `MemberCard.user` uses `on_delete=models.PROTECT` to prevent accidental user deletion
- Attempting to delete a user with a card will raise `ProtectedError`

### Token Expiration
- Photo upload tokens expire after 72 hours (configurable via `PHOTO_TOKEN_EXPIRY_HOURS`)
- Expired tokens show a friendly message directing users to contact support

## Developer Branding (Vadom Data Consulting)

The platform includes developer credit for Vadom Data Consulting in the following locations:

| Location | Logo Type | File |
|----------|-----------|------|
| Public website footer | White logo | `templates/base.html` |
| Admin login page | Color logo | `dashboard/templates/dashboard/login.html` |
| Member login page | Color logo | `members/templates/members/login.html` |
| Card verification page (QR) | Color logo | `carnets/templates/carnets/verificar.html` |
| Member card PDF footer | Text credit | `carnets/utils.py` |
| All email templates | White logo (S3) | `templates/emails/`, `admissions/templates/admissions/emails/`, `carnets/templates/carnets/emails/` |

**Logo Files:**
- `static/images/vadom/vadom_logo.png` - Color logo for light backgrounds
- `static/images/vadom/vadom_logo_white.png` - White logo for dark backgrounds
- S3 URL: `https://vadomdata.s3.amazonaws.com/asnc/static/images/vadom/vadom_logo_white.png`

## Deployment Checklist

When deploying new changes (production lives at `/opt/asnc_web`):

```bash
# 1. Pull the latest code
cd /opt/asnc_web && git pull

# 2. Activate venv and install dependencies (DON'T skip this — missing deps cause
#    ModuleNotFoundError at runtime, e.g. xlsxwriter for the Excel export)
source venv/bin/activate
pip install -r requirements.txt

# 3. Apply migrations (commit migrations from dev — never run makemigrations in prod)
python manage.py migrate

# 4. Collect static files
python manage.py collectstatic --noinput

# 5. Restart server
sudo systemctl restart gunicorn  # or your server process
```

> Migrations are generated in development (`makemigrations`), committed to git, and only **applied** (`migrate`) in production.

## Future Enhancements (TODO)

- [x] ~~Member directory~~ (Implemented)
- [x] ~~Auto-create user account on approval~~ (Implemented)
- [x] ~~Digital member cards with QR~~ (Implemented)
- [x] ~~Role-based access control~~ (Implemented)
- [x] ~~Mobile responsive design~~ (Implemented - both portals)
- [ ] REST API endpoints
- [ ] Payment integration
- [ ] Two-factor authentication
- [ ] Celery for async email queue
- [ ] Migrate to Amazon SES for better deliverability
- [x] ~~Events management system~~ (Implemented - superadmin CRUD, agenda, next event in the hero)
- [x] ~~Observatorio ENSO en la portada~~ (Implementado - tablero con datos NOAA)
- [ ] Email open/click tracking
- [ ] Bulk email with rate limiting
- [x] ~~Card renewal workflow~~ (Implemented - CardRenewView)
- [x] ~~Member self-service profile editing~~ (Implemented - MemberProfileEditView)
- [x] ~~Password change for members~~ (Implemented - MemberPasswordChangeView)
- [x] ~~Membership duration display~~ (Implemented - years/months calculation)
- [x] ~~Unified approval email~~ (Welcome + password link in single email)
- [x] ~~Password status tracking~~ (Indicators in application list/detail)
- [x] ~~Resend password email~~ (Button in application detail for pending users)
- [x] ~~Google Analytics integration~~ (GA4 with gtag.js)
- [x] ~~SEO sitemap~~ (Includes home, about, events, application pages)
- [x] ~~Race condition protection~~ (Atomic transactions with select_for_update)
- [x] ~~Photo token expiration~~ (72-hour expiry for security)
- [x] ~~Cascade delete protection~~ (PROTECT on MemberCard.user)
- [x] ~~Developer branding~~ (Vadom Data Consulting credit in footer, emails, PDF)

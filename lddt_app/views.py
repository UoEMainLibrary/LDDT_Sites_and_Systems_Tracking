# Python standard library

from datetime import *
from collections import defaultdict
from urllib.parse import urlsplit
import calendar
import json
import os
# Django
from django.db import transaction
from django.db.models import Q, Count, Max, Min, OuterRef, Subquery
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse, JsonResponse
from django.core.cache import cache
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe, require_http_methods
from django.core.management import call_command
# Date utilities
from dateutil.relativedelta import relativedelta
# Google Analytics
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    RunReportRequest,
    RunRealtimeReportRequest,
    DateRange,
    Metric,
    Dimension,
)
from google.oauth2 import service_account
# Excel reporting
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
# Local application
from .forms import *
from .filters import WebsiteFilter, VmFilter, shortwebsiteFilter, shortvmFilter
from .models import *
import logging
logger = logging.getLogger(__name__)

@login_required
#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    HOME
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################
def home(request):
    today = timezone.now().date()
    soon_date = today + timedelta(days=30)

    sites = Website.objects.filter(
        Q(type__name__exact="SITE")
    )

    active_sites = sites.exclude(activity__name__exact="DECOMMISSIONED")

    websites = active_sites.order_by("ssl_expiry_date_new")

    count_all_sites = sites.count()
    count_all_active = sites.filter(activity__name__exact="ACTIVE").count()
    count_sites_workingon = sites.filter(tech_status__name__exact="WORKING ON").count()
    count_sites_cert_sent = sites.filter(tech_status__name__exact="CERT SENT").count()
    count_sites_issue = sites.filter(tech_status__name__exact="ISSUE").count()

    next_expiry = (
        active_sites
        .filter(
            ssl_expiry_date_new__isnull=False,
            ssl_expiry_date_new__gte=today
        )
        .order_by("ssl_expiry_date_new")
        .first()
    )

    count_ssl_expired = active_sites.filter(
        ssl_expiry_date_new__isnull=False,
        ssl_expiry_date_new__lt=today
    ).count()

    count_ssl_expiring_30 = active_sites.filter(
        ssl_expiry_date_new__isnull=False,
        ssl_expiry_date_new__gte=today,
        ssl_expiry_date_new__lte=soon_date
    ).count()

    count_http_ok = active_sites.filter(http_check_status="OK").count()
    count_http_blocked = active_sites.filter(http_check_status="BLOCKED").count()
    count_http_redirect = active_sites.filter(http_check_status="REDIRECT").count()
    count_http_offline = active_sites.filter(http_check_status="OFFLINE").count()
    count_http_ssl_error = active_sites.filter(http_check_status="SSL_ERROR").count()
    count_http_error = active_sites.filter(http_check_status="ERROR").count()

    count_global = active_sites.filter(url_access_scope="GLOBAL").count()
    count_edlan_only = active_sites.filter(url_access_scope="EDLAN_ONLY").count()
    count_manual_access = active_sites.filter(url_access_scope_manual=True).count()

    top_ssl_providers = (
        active_sites
        .exclude(ssl_certificate_provider__isnull=True)
        .exclude(ssl_certificate_provider="")
        .values("ssl_certificate_provider")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    provider_labels = [item["ssl_certificate_provider"] for item in top_ssl_providers]
    provider_counts = [item["total"] for item in top_ssl_providers]

    # -----------------subsites
    subsites = Website.objects.filter(Q(type__name__exact="SUB-SITE"))

    count_all_subsites = subsites.count()
    count_all_active_subsites = subsites.filter(activity__name__exact="ACTIVE").count()
    count_subsites_workingon = subsites.filter(tech_status__name__exact="WORKING ON").count()
    count_subsites_issue = subsites.filter(tech_status__name__exact="ISSUE").count()

    # -----------------VMs
    vms = Vm.objects.filter(vm_type__name__exact="VM")

    table_item_count_vms = vms.count()
    vms_working_on_status_count = vms.filter(vm_status__name__exact="Working On").count()
    vms_operational_count = table_item_count_vms - vms_working_on_status_count

    current_datetime_now_tostring = timezone.now()

    return render(request, "index.html", {
        # websites
        "websites": websites,
        "count_all_sites": count_all_sites,
        "count_all_active": count_all_active,
        "count_sites_workingon": count_sites_workingon,
        "count_sites_cert_sent": count_sites_cert_sent,
        "count_sites_issue": count_sites_issue,
        "next_expiry": next_expiry,
        "count_ssl_expired": count_ssl_expired,
        "count_ssl_expiring_30": count_ssl_expiring_30,
        "count_http_ok": count_http_ok,
        "count_http_blocked": count_http_blocked,
        "count_http_redirect": count_http_redirect,
        "count_http_offline": count_http_offline,
        "count_http_ssl_error": count_http_ssl_error,
        "count_http_error": count_http_error,
        "count_global": count_global,
        "count_edlan_only": count_edlan_only,
        "count_manual_access": count_manual_access,
        "provider_labels_json": json.dumps(provider_labels),
        "provider_counts_json": json.dumps(provider_counts),

        # subsites
        "count_all_subsites": count_all_subsites,
        "count_all_active_subsites": count_all_active_subsites,
        "count_subsites_workingon": count_subsites_workingon,
        "count_subsites_issue": count_subsites_issue,

        # VMs
        "table_item_count_vms": table_item_count_vms,
        "vms_working_on_status_count": vms_working_on_status_count,
        "vms_operational_count": vms_operational_count,

        "current_datetime_now_tostring": current_datetime_now_tostring,
    })

#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    WEBSITES
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

def websites_home(request):
    base_queryset = Website.objects.filter(
        Q(type__name__exact="SITE") &
        ~Q(activity__name__exact="DECOMMISSIONED")
    )

    websites = base_queryset.order_by("ssl_expiry_date_new")

    myFilter = WebsiteFilter(request.GET, queryset=websites)
    shortFilter = shortwebsiteFilter(request.GET, queryset=websites)

    websites = myFilter.qs

    next_expiry = (
        websites
        .filter(
            ssl_expiry_date_new__isnull=False,
            ssl_expiry_date_new__gte=timezone.now().date()
        )
        .order_by("ssl_expiry_date_new")
        .first()
    )

    current_datetime_now = datetime.now()
    current_datetime_now_tostring = current_datetime_now.strftime("%Y/%B")

    return render(request, "website/websites_home.html", {
        "websites": websites,
        "myFilter": myFilter,
        "shortFilter": shortFilter,
        "table_item_count_sites": websites.count(),
        "current_datetime_now_tostring": current_datetime_now_tostring,
        "next_expiry": next_expiry,
        "now": timezone.now(),
    })


def websites_ssl_exp_this_month(request):
    websites = Website.objects.filter(
        Q(type__name__exact="SITE")
    ).order_by('ssl_expiry_date')
    table_item_count_sites = Website.objects.filter(
        Q(type__name__exact="SITE")
    ).count
    myFilter = WebsiteFilter(request.GET, queryset=websites)
    shortFilter = shortwebsiteFilter(request.GET, queryset=websites)
    websites = myFilter.qs
    current_datetime_now = datetime.now()
    current_datetime_now_tostring = current_datetime_now.strftime("%Y/%B")

    return render(request, 'website/websites_expiry_this_month.html', {
        'websites': websites,
        'myFilter': myFilter,
        'shortFilter': shortFilter,
        'table_item_count_sites': table_item_count_sites,
        'current_datetime_now_tostring': current_datetime_now_tostring,
    })


def websites_investigate_decommissioned(request):
    websites = Website.objects.filter(
        Q(type__name__exact="SITE") & Q(activity__name__exact="INVESTIGATE") | Q(activity__name__exact="DECOMMISSIONED")
    ).order_by('ssl_expiry_date')
    table_item_count_sites = Website.objects.filter(
        Q(type__name__exact="SITE")
    ).count
    myFilter = WebsiteFilter(request.GET, queryset=websites)
    shortFilter = shortwebsiteFilter(request.GET, queryset=websites)
    websites = myFilter.qs
    current_datetime_now = datetime.now()
    current_datetime_now_tostring = current_datetime_now.strftime("%Y/%B")
    return render(request, 'website/websites_investigate_decommissioned.html', {
        'websites': websites,
        'myFilter': myFilter,
        'shortFilter': shortFilter,
        'table_item_count_sites': table_item_count_sites,
        'current_datetime_now_tostring': current_datetime_now_tostring,
    })


def websites_google_analytics(request):
    websites = Website.objects.filter(
        ~Q(activity__name__exact="DECOMMISSIONED") & Q(ga4_required__name__exact="Yes")
    ).order_by('ssl_expiry_date')
    table_item_count = Website.objects.filter(
        ~Q(activity__name__exact="DECOMMISSIONED") & Q(ga4_required__name__exact="Yes")
    ).count
    myFilter = WebsiteFilter(request.GET, queryset=websites)
    shortFilter = shortwebsiteFilter(request.GET, queryset=websites)
    websites = myFilter.qs
    current_datetime_now = datetime.now()
    current_datetime_now_tostring = current_datetime_now.strftime("%Y/%B")
    return render(request, 'website/websites_google_analytics.html', {
        'websites': websites,
        'myFilter': myFilter,
        'shortFilter': shortFilter,
        'table_item_count': table_item_count,
        'current_datetime_now_tostring': current_datetime_now_tostring,
    })


def websites_full_table(request):
    websites = Website.objects.all()
    vms = Vm.objects.all()
    table_item_count_sites = Website.objects.all().count
    table_item_count_vms = Vm.objects.all().count
    myFilter = WebsiteFilter(request.GET, queryset=websites)
    shortFilter = shortwebsiteFilter(request.GET, queryset=websites)
    websites = myFilter.qs

    # ssl_date = Website.ssl_date

    return render(request, 'website/website_full_table.html', {
        'websites': websites,
        'vms': vms,
        'myFilter': myFilter,
        'shortFilter': shortFilter,
        'table_item_count_sites': table_item_count_sites,
        'table_item_count_vms': table_item_count_vms,
    })


def websites_process_2(request):
    return render(request, 'website/websites_process_2.html')

def export_websites_excel(request):
    websites = Website.objects.all().order_by("common_name")

    wb = Workbook()
    ws = wb.active
    ws.title = "Websites"

    ws.append([
        "Status",
        "HTTP Code",
        "Expiry Date",
        "Common Name",
        "IP Address",
        "Access",
        "Server",
        "Load Balancer",
        "SSL Provider",
    ])

    for website in websites:
        ws.append([
            website.http_check_status or "N/A",
            website.http_status_code or "N/A",
            website.ssl_expiry_date_new.strftime("%Y-%m-%d") if website.ssl_expiry_date_new else "N/A",
            website.common_name or "N/A",
            website.url_ip or "N/A",
            website.url_access_scope or "N/A",
            website.server or "N/A",
            website.load_balancer or "N/A",
            website.ssl_certificate_provider or "N/A",
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="websites.xlsx"'

    wb.save(response)
    return response

@login_required
def export_website_report(request):

    # --------------------------------------------------
    # REPORTING PERIOD
    # Last 12 completed calendar months
    # --------------------------------------------------

    today = timezone.localdate()
    current_month = today.replace(day=1)

    report_months = [
        (current_month - relativedelta(months=i)).strftime("%Y-%m")
        for i in range(12, 0, -1)
    ]

    period_start = report_months[0]
    period_end = report_months[-1]

    # --------------------------------------------------
    # NORMALISE WEBSITE URL
    # --------------------------------------------------

    def normalise_url(value):

        if not value:
            return ""

        value = str(value).strip()

        if "://" not in value:
            value = "https://" + value

        try:
            parsed = urlsplit(value)

            hostname = (parsed.hostname or "").lower()
            path = parsed.path.rstrip("/")

            port = parsed.port

            if port and port not in (80, 443):
                hostname = f"{hostname}:{port}"

            return hostname + path

        except ValueError:
            return ""

    # --------------------------------------------------
    # CLEAN DATABASE VALUES
    # --------------------------------------------------

    def clean_value(value):

        if value is None:
            return ""

        value = str(value).strip()

        if value.lower() in [
            "",
            "-",
            "-----",
            "none",
            "n/a",
            "unknown",
            "not recorded"
        ]:
            return ""

        return value

    # --------------------------------------------------
    # SAFE EXCEL TEXT
    # --------------------------------------------------

    def safe_text(value):

        value = str(value if value is not None else "")

        if value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value

        return value

    # --------------------------------------------------
    # LOAD WEBSITE RECORDS
    # --------------------------------------------------

    websites = list(
        Website.objects.all().order_by("common_name")
    )

    # --------------------------------------------------
    # LOAD GA4 RECORDS
    # --------------------------------------------------

    ga4_lookup = defaultdict(list)

    for stat in GoogleAnalyticsStats.objects.all():

        key = normalise_url(stat.property_name)

        if key:
            ga4_lookup[key].append(stat)

    # --------------------------------------------------
    # LOAD VM RECORDS
    # --------------------------------------------------

    vm_hostname_lookup = defaultdict(list)
    vm_ip_lookup = defaultdict(list)

    for vm in Vm.objects.all():

        hostname = clean_value(vm.hostname).lower().rstrip(".")
        ip_address = clean_value(vm.ip_address)

        if hostname:
            vm_hostname_lookup[hostname].append(vm)

        if ip_address:
            vm_ip_lookup[ip_address].append(vm)

    # --------------------------------------------------
    # CREATE EXCEL WORKBOOK
    # --------------------------------------------------

    wb = Workbook()

    ws = wb.active
    ws.title = "Website Report"

    headers = [
        "URL",
        "Description",
        "Average Monthly Views",
        "Months of Data",
        "Application",
        "Server",
        "Technology Stack",
        "Vulnerabilities",
        "GA4 Last Updated",
        "GA4 Match Status",
        "VM Match Status",
    ]

    ws.append(headers)

    # --------------------------------------------------
    # PROCESS EACH WEBSITE
    # --------------------------------------------------

    for website in websites:

        website_url = clean_value(website.url)
        description = clean_value(website.function)
        application = clean_value(website.application)
        server_name = clean_value(website.server)

        vulnerability = clean_value(
            website.vulnerability_checked
        )

        # ----------------------------------------------
        # GA4 MATCHING
        # ----------------------------------------------

        average_views = "N/A"
        months_of_data = 0
        ga4_last_updated = "N/A"
        ga4_match_status = "No matching GA4 property"

        website_key = normalise_url(website_url)

        ga4_matches = ga4_lookup.get(website_key, [])

        if len(ga4_matches) > 1:

            ga4_match_status = "Multiple matching GA4 properties"

        elif len(ga4_matches) == 1:

            ga4_stat = ga4_matches[0]

            ga4_match_status = "Matched by property name"

            monthly_data = ga4_stat.monthly_views_data or {}

            valid_views = []

            if ga4_stat.last_synced_at:

                sync_date = ga4_stat.last_synced_at.date()

                sync_month = sync_date.strftime("%Y-%m")

                ga4_last_updated = sync_date.strftime(
                    "%Y-%m-%d"
                )

                if isinstance(monthly_data, dict):

                    for month in report_months:

                        # Exclude potentially incomplete months
                        if month >= sync_month:
                            continue

                        # Exclude months before GA4 collection
                        if ga4_stat.earliest_data_date:

                            earliest = ga4_stat.earliest_data_date

                            earliest_month = earliest.strftime(
                                "%Y-%m"
                            )

                            if month < earliest_month:
                                continue

                            if (
                                month == earliest_month
                                and earliest.day > 1
                            ):
                                continue

                        if month not in monthly_data:
                            continue

                        views = monthly_data[month]

                        try:

                            if isinstance(views, bool):
                                continue

                            views = int(views)

                            if views >= 0:
                                valid_views.append(views)

                        except (TypeError, ValueError, OverflowError):
                            continue

            months_of_data = len(valid_views)

            if months_of_data:

                average_views = round(
                    sum(valid_views) / months_of_data
                )

                if months_of_data < 12:
                    ga4_match_status += " - Partial data"

            else:

                ga4_match_status += " - No complete months"

        # ----------------------------------------------
        # VM MATCHING
        # ----------------------------------------------

        matched_vm = None
        vm_match_status = "No matching VM"

        server = server_name.lower().rstrip(".")

        vm_ip = clean_value(
            website.vm_ip_address
        )

        hostname_matches = vm_hostname_lookup.get(
            server, []
        )

        ip_matches = vm_ip_lookup.get(
            vm_ip, []
        )

        if len(hostname_matches) == 1:

            candidate = hostname_matches[0]

            if ip_matches and candidate not in ip_matches:

                vm_match_status = "Hostname/IP conflict"

            else:

                matched_vm = candidate
                vm_match_status = "Matched by hostname"

        elif len(hostname_matches) > 1:

            vm_match_status = "Multiple hostname matches"

        elif len(ip_matches) == 1:

            matched_vm = ip_matches[0]
            vm_match_status = "Matched by IP address"

        elif len(ip_matches) > 1:

            vm_match_status = "Multiple IP address matches"

        # ----------------------------------------------
        # TECHNOLOGY STACK
        # ----------------------------------------------

        technology_stack = []

        if application:
            technology_stack.append(
                f"Application: {application}"
            )

        if matched_vm:

            technology_fields = [
                ("VM application", matched_vm.application),
                ("OS", matched_vm.os_centos_assumed),
                ("Apache", matched_vm.httpd),
                ("Recorded OS / NGINX field", matched_vm.nginx),
                ("Database", matched_vm.db),
                ("PHP", matched_vm.php),
                ("Java", matched_vm.java),
                ("Python", matched_vm.python),
                ("Tomcat", matched_vm.tomcat),
                ("NPM", matched_vm.npm),
            ]

            for label, value in technology_fields:

                value = clean_value(value)

                if value:
                    technology_stack.append(
                        f"{label}: {value}"
                    )

        technology_stack_text = (
            "\n".join(technology_stack)
            if technology_stack
            else "Not recorded"
        )

        # ----------------------------------------------
        # ADD WEBSITE ROW
        # ----------------------------------------------

        ws.append([
            safe_text(website_url or "N/A"),
            safe_text(description or "Not recorded"),
            average_views,
            months_of_data,
            safe_text(application or "Not recorded"),
            safe_text(server_name or "Not recorded"),
            safe_text(technology_stack_text),
            safe_text(vulnerability or "Not recorded"),
            ga4_last_updated,
            ga4_match_status,
            vm_match_status,
        ])

        # Clickable website URL

        url_cell = ws.cell(
            row=ws.max_row,
            column=1
        )

        if website_url.lower().startswith(
            ("https://", "http://")
        ):
            url_cell.hyperlink = website_url

            url_cell.font = Font(
                color="0563C1",
                underline="single"
            )

    # --------------------------------------------------
    # FORMAT HEADER
    # --------------------------------------------------

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="563D7C"
    )

    for cell in ws[1]:

        cell.fill = header_fill

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    ws.row_dimensions[1].height = 30

    # --------------------------------------------------
    # FORMAT DATA ROWS
    # --------------------------------------------------

    alternate_fill = PatternFill(
        fill_type="solid",
        fgColor="F2F2F7"
    )

    for row in ws.iter_rows(min_row=2):

        for cell in row:

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

            if cell.row % 2 == 0:
                cell.fill = alternate_fill

        row[2].number_format = "#,##0"

        row[2].alignment = Alignment(
            horizontal="right",
            vertical="top"
        )

        row[3].alignment = Alignment(
            horizontal="center",
            vertical="top"
        )

    # --------------------------------------------------
    # COLUMN WIDTHS
    # --------------------------------------------------

    column_widths = {
        1: 55,   # URL
        2: 60,   # Description
        3: 22,   # Average Monthly Views
        4: 16,   # Months of Data
        5: 25,   # Application
        6: 45,   # Server
        7: 50,   # Technology Stack
        8: 45,   # Vulnerabilities
        9: 20,   # GA4 Last Updated
        10: 42,  # GA4 Match Status
        11: 30,  # VM Match Status
    }

    for column, width in column_widths.items():

        ws.column_dimensions[
            get_column_letter(column)
        ].width = width

    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions

    # --------------------------------------------------
    # REPORT INFORMATION SHEET
    # --------------------------------------------------

    info = wb.create_sheet("Report Information")

    information = [
        [
            "Report",
            "Digital Library Website Report"
        ],
        [
            "Generated",
            today.strftime("%Y-%m-%d")
        ],
        [
            "Reporting period start",
            period_start
        ],
        [
            "Reporting period end",
            period_end
        ],
        [
            "Total website records",
            len(websites)
        ],
        [
            "Average Monthly Views",
            "Average of available complete calendar months "
            "within the reporting period."
        ],
        [
            "Missing months",
            "Excluded from the average, not treated as zero."
        ],
        [
            "Months of Data",
            "Number of monthly values used in the calculation."
        ],
        [
            "GA4 matching",
            "Exact normalised URL and GA4 property name match. "
            "Property-level statistics may include other URLs. "
            "Figures should not be summed across websites "
            "without checking property coverage."
        ],
        [
            "Server",
            "Server hostname recorded against the website "
            "in the Tracking App database."
        ],
        [
            "Technology Stack",
            "Existing website and VM information. "
            "VM information may describe shared infrastructure."
        ],
        [
            "Vulnerabilities",
            "Existing recorded vulnerability information. "
            "Not a new vulnerability assessment."
        ],
        [
            "Missing information",
            "N/A or Not recorded does not indicate zero usage "
            "or absence of vulnerabilities."
        ],
        [
            "Website scope",
            "All website records, including inactive or "
            "decommissioned records where present."
        ],
    ]

    for item in information:
        info.append(item)

    info.column_dimensions["A"].width = 32
    info.column_dimensions["B"].width = 110

    for row in info.iter_rows():

        row[0].font = Font(bold=True)

        for cell in row:

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

        info.row_dimensions[row[0].row].height = 32

    # --------------------------------------------------
    # RETURN EXCEL FILE
    # --------------------------------------------------

    filename = (
        f"website_report_{today.strftime('%Y-%m-%d')}.xlsx"
    )

    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument"
            ".spreadsheetml.sheet"
        )
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    wb.save(response)

    return response


############################# WEBSITES CRUD
def create_website(request):
    website_form = WebsiteForm(request.POST or None)
    if website_form.is_valid():
        website_form.save()
        return redirect('websites_home')
    return render(request, 'website_form.html', {'website_form': website_form})


def website_details(request, id):
    website = Website.objects.get(id=id)
    return render(request, 'website/website_details.html', {'website': website})


def update_website(request, id):

    website = Website.objects.get(id=id)

    website_form = WebsiteForm(
        request.POST or None,
        instance=website
    )

    if website_form.is_valid():

        website_form.save()

        return redirect(
            'website_details',
            website.id
        )

    return render(
        request,
        'website_form.html',
        {
            'website_form': website_form,
            'website': website
        }
    )


def delete_website(request, id):
    website = Website.objects.get(id=id)
    if request.method == 'POST':
        website.delete()
        return redirect('websites_home')

    return render(request, 'website/website_delete_confirmation.html', {'website': website})

#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    SUBSITES
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################
def lddt_subsites_home(request):
    websites = Website.objects.filter(
        Q(type__name__exact="SUB-SITE")
    )
    table_item_count_subsites = Website.objects.filter(
        Q(type__name__exact="SUB-SITE")
    ).count
    myFilter = WebsiteFilter(request.GET, queryset=websites)
    shortFilter = shortwebsiteFilter(request.GET, queryset=websites)
    websites = myFilter.qs

    return render(request, 'website/subsites_home.html', {
        'websites': websites,
        'myFilter': myFilter,
        'shortFilter': shortFilter,
        'table_item_count_subsites': table_item_count_subsites,
    })

############################# SUB-SITES CRUD

def subsite_details(request, id):
    website = Website.objects.get(id=id)
    return render(request, 'website/subsite_details.html', {'website': website})


def create_subsite(request):
    website_form = WebsiteForm(request.POST or None)
    if website_form.is_valid():
        website_form.save()
        return redirect('lddt_subsites_home')

    return render(request, 'subsite_form.html', {'website_form': website_form})


#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    VM's
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

def vm_home(request):
    vms = Vm.objects.all()
    table_item_count_vms = Vm.objects.count()
    myFilter = VmFilter(request.GET, queryset=vms)
    shortFilter = shortvmFilter(request.GET, queryset=vms)
    vms = myFilter.qs

    last_cron_run = Vm.objects.exclude(last_cron_run__isnull=True).order_by('-last_cron_run').values_list('last_cron_run', flat=True).first()

    return render(request, 'vm/vms_home.html', {
        'vms': vms,
        'myFilter': myFilter,
        'shortFilter': shortFilter,
        'table_item_count_vms': table_item_count_vms,
        'last_cron_run': last_cron_run,
    })

@require_POST
def run_vm_update(request):
    try:
        call_command('script_copy_properties')
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def vms_working_on(request):
    vms_working_on_status = Vm.objects.filter(
        Q(vm_type__name__exact="VM") & Q(vm_status__name__exact="Working On")
    )
    vms_working_on_status_count = Vm.objects.filter(
        Q(vm_type__name__exact="VM") & Q(vm_status__name__exact="Working On")
    ).count
    return render(request, 'vm/vms_working_on.html', {
        'vms_working_on_status': vms_working_on_status,
        'vms_working_on_status_count': vms_working_on_status_count,
    })


def vms_investigate(request):
    vms_investigate_status = Vm.objects.filter(
        Q(vm_type__name__exact="VM") & Q(vm_status__name__exact="Investigate")
    )
    vms_investigate_status_count = Vm.objects.filter(
        Q(vm_type__name__exact="VM") & Q(vm_status__name__exact="Investigate")
    ).count
    return render(request, 'vm/vms_investigate.html', {
        'vms_investigate_status': vms_investigate_status,
        'vms_investigate_status_count': vms_investigate_status_count,
    })


############################# VM's CRUD

def vm_details(request, id):
    vm = Vm.objects.get(id=id)
    return render(request, 'vm/vm_details.html', {'vm': vm})


def create_vm(request):
    vm_form = VmForm(request.POST or None)
    if vm_form.is_valid():
        vm_form.save()
        return redirect('vms_home')
    return render(request, 'vm_form.html', {'vm_form': vm_form})


def update_vm(request, id):
    vm = Vm.objects.get(id=id)
    vm_form = VmForm(request.POST or None, instance=vm)

    if vm_form.is_valid():
        vm_form.save()
        return redirect('vms_home')

    return render(request, 'vm_form.html', {'vm_form': vm_form, 'vm': vm})


def delete_vm(request, id):
    vm = Vm.objects.get(id=id)

    if request.method == 'POST':
        vm.delete()
        return redirect('vms_home')

    return render(request, 'vm/vm_delete_confirmation.html', {'vm': vm})


#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    TUTORIALS
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

def tutorials_home(request):
    return render(request, 'tutorials/tutorials_home.html')


#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    WHAT CERTIFICATE
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

def what_ssl_certificate(request):
    return render(request, 'tutorials/what_ssl_cert.html')


#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    RENEW
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

def renew_existing_certificate(request):
    return render(request, 'tutorials/renew_existing_certificate.html')


#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    TECHNICAL DOCUMENTATION
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

def tech_docs_home(request):
    return render(request, 'tech_docs/tech_docs_home.html')


#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    ACCESSIBILITY STATEMENT
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

@login_required
@permission_required('lddt_app.change_tasked_to', raise_exception=True)
@require_safe
def manage_temp_staff(request):
    staff = list(Tasked_to.objects.order_by('name', 'pk'))
    statements = AccessStatement.objects.all()
    counts = dict(statements.exclude(wa_statement_tasked_to_last_id=None)
                  .values_list('wa_statement_tasked_to_last_id').annotate(total=Count('pk')))
    for person in staff:
        person.assigned_count = counts.get(person.pk, 0)
    return render(request, 'access_statement/manage_temp_staff.html', {
        'staff': staff,
        'total_staff': len(staff),
        'active_staff': sum(person.is_active for person in staff),
        'assigned_websites': sum(counts.values()),
        'unassigned_websites': statements.filter(wa_statement_tasked_to_last_id=None).count(),
    })


def access_statement_home(request):
    access_statements = AccessStatement.objects.select_related("wa_statement_tasked_to_last").all()
    access_statements_all_count = AccessStatement.objects.all().count
    return render(request, 'access_statement/access_statement_home.html', {
        'access_statements': access_statements,
        'access_statements_all_count': access_statements_all_count,
    })


############################# ACCESSIBILITY STATEMENT CRUD

def create_access_statement(request):
    access_statement_form = AccessStatementForm(request.POST or None)
    if access_statement_form.is_valid():
        access_statement_form.save()
        return redirect('access_statement_home')
    return render(request, 'create_access_statement_form.html', {
        'access_statement_form': access_statement_form,
    })


def access_statement_details(request, id):
    access_statement = AccessStatement.objects.get(id=id)
    return render(request, 'access_statement/access_statement_details.html', {'access_statement': access_statement})


def update_access_statement(request, id):
    access_statement = AccessStatement.objects.get(id=id)
    access_statement_form = AccessStatementForm(request.POST or None, instance=access_statement)

    if access_statement_form.is_valid():
        access_statement_form.save()
        return redirect('access_statement_home')

    return render(request, 'create_access_statement_form.html',
                  {'access_statement_form': access_statement_form, 'access_statement': access_statement})


def delete_statement(request, id):
    access_statement = AccessStatement.objects.get(id=id)

    if request.method == 'POST':
        access_statement.delete()
        return redirect('access_statement_home')

    return render(request, 'access_statement/delete_statement.html', {'access_statement': access_statement})

#######################################################################################################################
# ---------------------------------------------------------------------------------------------------------------------
#                                                    GOOGLE ANALYTICS GA4
# ---------------------------------------------------------------------------------------------------------------------
#######################################################################################################################

# === Main view ===
def ga4_report(request):
    stats = GoogleAnalyticsStats.objects.all().order_by("property_name")

    total_services = stats.count()

    last_update_obj = (
        GoogleAnalyticsStats.objects
        .exclude(last_synced_at__isnull=True)
        .order_by("-last_synced_at")
        .first()
    )

    months = []

    sample = stats.first()

    if sample:
        month_keys = set()

        if sample.monthly_users_data:
            month_keys.update(sample.monthly_users_data.keys())

        if sample.monthly_sessions_data:
            month_keys.update(sample.monthly_sessions_data.keys())

        if sample.monthly_views_data:
            month_keys.update(sample.monthly_views_data.keys())

        months = sorted(month_keys)

    properties = []

    for stat in stats:
        properties.append({
            "property_id": stat.property_id,
            "property_name": stat.property_name,

            # GA4 web-stream Measurement IDs
            "ga4_measurement_ids": stat.ga4_measurement_ids or [],

            "earliest_data_date": stat.earliest_data_date,

            # Active users by month
            "monthly_users_data": stat.monthly_users_data or {},

            # Sessions by month
            "monthly_sessions_data": stat.monthly_sessions_data or {},

            # Page views shown as visits in the template
            "monthly_visits_data": stat.monthly_views_data or {},
        })

    context = {
        "properties": properties,
        "months": months,
        "total_services": total_services,
        "last_update": (
            last_update_obj.last_synced_at
            if last_update_obj
            else None
        ),
    }

    return render(
        request,
        "ga4_reports.html",
        context,
    )


def ga4_years_visits(request):
    months = []
    today = date.today()

    for i in range(11, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        months.append(f"{y}-{m:02d}")

    property_ids = GoogleAnalyticsStats.objects.values_list("property_id", flat=True).distinct()

    properties = []
    yearly_columns = set()

    for pid in property_ids:
        latest_date = (
            GoogleAnalyticsStats.objects
            .filter(property_id=pid)
            .aggregate(Max("date"))["date__max"]
        )
        stat = GoogleAnalyticsStats.objects.get(property_id=pid, date=latest_date)

        # Directly use the field, no json.loads needed
        monthly_data = stat.monthly_users_data or {}

        yearly_data = defaultdict(int)
        for month_key, value in monthly_data.items():
            year = int(month_key.split("-")[0])
            yearly_data[year] += int(value)
            yearly_columns.add(year)

        stat.monthly_data = monthly_data
        stat.yearly_data = yearly_data

        properties.append(stat)

    context = {
        "properties": properties,
        "months": months,
        "yearly_columns": sorted(yearly_columns),
    }

    return render(request, "ga4_pages/ga4_years_visits.html", context)

def ga4_last_12_months_sessions(request):
    months = []
    today = date.today()

    for i in range(11, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        months.append(f"{y}-{m:02d}")

    property_ids = GoogleAnalyticsStats.objects.values_list("property_id", flat=True).distinct()

    properties = []
    yearly_columns = set()

    for pid in property_ids:
        latest_date = (
            GoogleAnalyticsStats.objects
            .filter(property_id=pid)
            .aggregate(Max("date"))["date__max"]
        )

        stat = GoogleAnalyticsStats.objects.get(property_id=pid, date=latest_date)

        monthly_sessions = stat.monthly_sessions_data or {}

        yearly_data = defaultdict(int)
        for month_key, value in monthly_sessions.items():
            year = int(month_key.split("-")[0])
            yearly_data[year] += int(value)
            yearly_columns.add(year)

        stat.monthly_sessions = monthly_sessions
        stat.yearly_data_sessions = yearly_data

        properties.append(stat)

    context = {
        "properties": properties,
        "months": months,
        "yearly_columns": sorted(yearly_columns),
    }

    return render(request, "ga4_pages/ga4_12mts_sessions.html", context)





def _pct_change_series(values):
    """
    values: list[int]
    returns: list[float|None] same length (first None; also None if previous month is 0)
    """
    out = [None]
    for i in range(1, len(values)):
        prev = values[i - 1]
        curr = values[i]
        if prev == 0:
            out.append(None)
        else:
            out.append(round(((curr - prev) / prev) * 100.0, 2))
    return out


def top_properties_last12m_sessions_chart(request):
    today = timezone.localdate()

    # Last 12 months keys and labels
    month_keys = []
    month_labels = []
    for i in range(11, -1, -1):
        d = today - relativedelta(months=i)
        month_keys.append(d.strftime("%Y-%m"))
        month_labels.append(d.strftime("%b %Y"))

    # Latest snapshot date per property
    latest_date_subq = (
        GoogleAnalyticsStats.objects
        .filter(property_id=OuterRef("property_id"))
        .order_by("-date")
        .values("date")[:1]
    )

    # Latest row per property (so JSON reflects the most recent sync)
    latest_rows = (
        GoogleAnalyticsStats.objects
        .annotate(latest_date=Subquery(latest_date_subq))
        .filter(date=Subquery(latest_date_subq))
        .only("property_id", "property_name", "monthly_sessions_data")
    )

    ranked = []
    for row in latest_rows:
        msd = row.monthly_sessions_data or {}
        sessions_series = [int(msd.get(k, 0) or 0) for k in month_keys]
        total_12m = sum(sessions_series)  # rank by total sessions over 12 months
        ranked.append((total_12m, row.property_id, row.property_name, sessions_series))

    ranked.sort(key=lambda x: x[0], reverse=True)
    top10 = ranked[:10]

    # Chart 1: monthly sessions datasets
    sessions_datasets = []
    # Chart 2: monthly growth datasets
    growth_datasets = []

    for total_12m, pid, name, sessions_series in top10:
        sessions_datasets.append({
            "label": name,
            "data": sessions_series,
            "tension": 0.25,
        })

        growth_series = _pct_change_series(sessions_series)
        growth_datasets.append({
            "label": name,
            "data": growth_series,
            "tension": 0.25,
            "spanGaps": True,  # draw across None values
        })

    context = {
        "labels_json": json.dumps(month_labels),
        "datasets_json": json.dumps(sessions_datasets),
        "growth_datasets_json": json.dumps(growth_datasets),
    }
    return render(request, "ga4_pages/top_properties_last12m_sessions_chart.html", context)

def ga4_last_12_months_active_users(request):
    # last 12 months keys YYYY-MM
    today = date.today()
    months = []
    for i in range(11, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        months.append(f"{y}-{m:02d}")

    # latest row per property
    property_ids = GoogleAnalyticsStats.objects.values_list("property_id", flat=True).distinct()

    properties = []
    for pid in property_ids:
        latest_date = (
            GoogleAnalyticsStats.objects
            .filter(property_id=pid)
            .aggregate(Max("date"))["date__max"]
        )
        stat = GoogleAnalyticsStats.objects.get(property_id=pid, date=latest_date)

        # ✅ make it match the table template (dict with YYYY-MM keys)
        stat.monthly_data = stat.monthly_users_data or {}

        properties.append(stat)

    context = {
        "properties": sorted(properties, key=lambda s: (s.property_name or "").lower()),
        "months": months,
    }
    return render(request, "ga4_pages/ga4_12mts_active_users.html", context)







from collections import defaultdict
from dateutil.relativedelta import relativedelta

from django.db.models import OuterRef, Subquery
from django.http import HttpResponse
from django.utils import timezone

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from lddt_app.models import GoogleAnalyticsStats


def _pct_change_series(values):
    out = [None]
    for i in range(1, len(values)):
        prev = values[i - 1]
        curr = values[i]
        if prev == 0:
            out.append(None)
        else:
            out.append(round(((curr - prev) / prev) * 100.0, 2))
    return out


def _safe_sheet_title(title: str) -> str:
    bad = ['\\', '/', '*', '?', ':', '[', ']']
    for ch in bad:
        title = title.replace(ch, " ")
    return title[:31] or "Sheet"


def _add_sheet(wb: Workbook, title: str, headers: list, rows: list):
    ws = wb.create_sheet(title=_safe_sheet_title(title))
    ws.append(headers)

    for r in rows:
        ws.append(r)

    for col_idx, header in enumerate(headers, start=1):
        ws.cell(row=1, column=col_idx).font = ws.cell(row=1, column=col_idx).font.copy(bold=True)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(len(str(header)) + 2, 12), 40)

    return ws


def ga4_export_all_excel(request):
    today = timezone.localdate()
    month_keys = [(today - relativedelta(months=i)).strftime("%Y-%m") for i in range(11, -1, -1)]

    latest_date_subq = (
        GoogleAnalyticsStats.objects
        .filter(property_id=OuterRef("property_id"))
        .order_by("-date")
        .values("date")[:1]
    )

    latest_rows = (
        GoogleAnalyticsStats.objects
        .annotate(_latest_date=Subquery(latest_date_subq))
        .filter(date=Subquery(latest_date_subq))
        .only(
            "property_id", "property_name", "date",
            "daily_users", "monthly_users",
            "earliest_data_date",
            "monthly_users_data",
            "monthly_sessions_data",
        )
    )

    # Collect available years (from monthly_users_data)
    years_set = set()
    for r in latest_rows:
        for k in (r.monthly_users_data or {}).keys():
            try:
                years_set.add(int(k.split("-")[0]))
            except Exception:
                pass
    years = sorted(years_set)

    # ---- Sheet 1: Visits last 12 months (your existing meaning)
    headers_12m_visits = ["property_id", "property_name", "latest_date"] + month_keys + ["daily_users", "monthly_users"]
    rows_12m_visits = []
    for r in latest_rows.order_by("property_name"):
        mud = r.monthly_users_data or {}
        rows_12m_visits.append(
            [r.property_id, r.property_name, r.date.isoformat()]
            + [int(mud.get(m, 0) or 0) for m in month_keys]
            + [r.daily_users, r.monthly_users]
        )

    # ---- Sheet 2: Visits by year
    headers_year_visits = ["property_id", "property_name", "latest_date"] + [str(y) for y in years]
    rows_year_visits = []
    for r in latest_rows.order_by("property_name"):
        mud = r.monthly_users_data or {}
        yearly = defaultdict(int)
        for mk, val in mud.items():
            try:
                yearly[int(mk.split("-")[0])] += int(val or 0)
            except Exception:
                continue
        rows_year_visits.append(
            [r.property_id, r.property_name, r.date.isoformat()] + [yearly.get(y, 0) for y in years]
        )

    # ---- Sheet 3: Sessions last 12 months
    headers_12m_sessions = ["property_id", "property_name", "latest_date"] + month_keys
    rows_12m_sessions = []
    for r in latest_rows.order_by("property_name"):
        msd = r.monthly_sessions_data or {}
        rows_12m_sessions.append(
            [r.property_id, r.property_name, r.date.isoformat()]
            + [int(msd.get(m, 0) or 0) for m in month_keys]
        )

    # ✅ NEW ---- Sheet 4: Active Users last 12 months
    headers_12m_active_users = ["property_id", "property_name", "latest_date"] + month_keys
    rows_12m_active_users = []
    for r in latest_rows.order_by("property_name"):
        mud = r.monthly_users_data or {}
        rows_12m_active_users.append(
            [r.property_id, r.property_name, r.date.isoformat()]
            + [int(mud.get(m, 0) or 0) for m in month_keys]
        )

    # ---- Top 10 ranking (by total sessions)
    ranked = []
    for r in latest_rows:
        msd = r.monthly_sessions_data or {}
        series = [int(msd.get(m, 0) or 0) for m in month_keys]
        ranked.append((sum(series), r, series))

    ranked.sort(key=lambda x: x[0], reverse=True)
    top10 = ranked[:10]

    # ---- Sheet 5: Top 10 sessions
    headers_top10_sessions = ["rank", "property_id", "property_name"] + month_keys + ["total_12m"]
    rows_top10_sessions = []
    for idx, (total, r, series) in enumerate(top10, start=1):
        rows_top10_sessions.append([idx, r.property_id, r.property_name] + series + [total])

    # ---- Sheet 6: Top 10 growth %
    headers_top10_growth = ["rank", "property_id", "property_name"] + month_keys
    rows_top10_growth = []
    for idx, (total, r, series) in enumerate(top10, start=1):
        growth = _pct_change_series(series)
        growth_out = ["" if g is None else g for g in growth]
        rows_top10_growth.append([idx, r.property_id, r.property_name] + growth_out)

    # ---- Build workbook
    wb = Workbook()
    wb.remove(wb.active)

    _add_sheet(wb, "Visits 12 months", headers_12m_visits, rows_12m_visits)
    _add_sheet(wb, "Visits by year", headers_year_visits, rows_year_visits)
    _add_sheet(wb, "Sessions 12 months", headers_12m_sessions, rows_12m_sessions)
    _add_sheet(wb, "Active users 12m", headers_12m_active_users, rows_12m_active_users)  # ✅ NEW
    _add_sheet(wb, "Top10 Sessions 12m", headers_top10_sessions, rows_top10_sessions)
    _add_sheet(wb, "Top10 Growth %", headers_top10_growth, rows_top10_growth)

    filename = f"ga4_export_{today.isoformat()}.xlsx"
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response

@login_required
@permission_required('lddt_app.change_tasked_to', raise_exception=True)
@permission_required('lddt_app.add_tasked_to', raise_exception=True)
@require_http_methods(['GET', 'POST'])
def add_temp_staff(request):
    form = TempStaffForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('manage_temp_staff')
    return render(request, 'access_statement/temp_staff_form.html', {'form': form, 'heading': 'Add Staff / Student'})

@login_required
@permission_required('lddt_app.change_tasked_to', raise_exception=True)
@require_http_methods(['GET', 'POST'])
def edit_temp_staff(request, pk):
    person = get_object_or_404(Tasked_to, pk=pk)
    form = TempStaffForm(request.POST if request.method == 'POST' else None, instance=person)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('manage_temp_staff')
    return render(request, 'access_statement/temp_staff_form.html', {'form': form, 'heading': 'Edit Staff / Student'})

@login_required
@permission_required('lddt_app.change_tasked_to', raise_exception=True)
@require_POST
def set_temp_staff_status(request, pk):
    person = get_object_or_404(Tasked_to, pk=pk)
    status = request.POST.get('status')
    if status not in ('active', 'inactive'):
        return HttpResponse('Invalid status', status=400)
    person.is_active = status == 'active'
    person.save(update_fields=['is_active', 'updated_at'])
    return redirect('manage_temp_staff')


@login_required
@permission_required('lddt_app.change_tasked_to', raise_exception=True)
@permission_required('lddt_app.delete_tasked_to', raise_exception=True)
@require_POST
def delete_temp_staff(request, pk):
    with transaction.atomic():
        person = get_object_or_404(Tasked_to.objects.select_for_update(), pk=pk)
        if AccessStatement.objects.filter(wa_statement_tasked_to_last_id=person.pk).exists():
            return HttpResponse(
                'Cannot delete this person while websites are assigned. '
                'Reassign or unassign those websites first.', status=409
            )
        person.delete()
    return redirect('manage_temp_staff')

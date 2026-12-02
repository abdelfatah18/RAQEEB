import csv
import io
from decimal import Decimal

from django.http import HttpResponse
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import readers
from .importer import run_import
from .specs import get_spec, template_headers


def _spec_or_404(resource):
    spec = get_spec(resource)
    if spec is None:
        raise NotFound()
    return spec


def _scoped(user, model):
    qs = model.objects.filter(organization=user.organization)
    if not user.sees_all and hasattr(model, "owner"):
        qs = qs.filter(owner=user)
    return qs


class ImportView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, resource):
        spec = _spec_or_404(resource)
        upload = request.FILES.get("file")
        if upload is None:
            return Response({"detail": "Attach a file in the 'file' field."}, status=400)
        if upload.size > readers.MAX_BYTES:
            return Response({"detail": "File is larger than 5 MB."}, status=400)
        try:
            headers, rows = readers.read_table(upload.name, upload.read())
        except readers.FileError as e:
            return Response({"detail": str(e)}, status=400)
        dry_run = str(request.data.get("dry_run", "")).lower() in ("1", "true", "yes")
        result = run_import(resource, spec, headers, rows, request.user.organization, request.user, dry_run)
        if "fatal" in result:
            return Response({"detail": result["fatal"]}, status=400)
        return Response(result)


class TemplateView(APIView):
    def get(self, request, resource):
        spec = _spec_or_404(resource)
        resp = HttpResponse(content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{resource}-template.csv"'
        resp.write("\ufeff")
        csv.writer(resp).writerow(template_headers(spec))
        return resp


def _value(obj, field):
    name = field["name"]
    if name == "company" and field["kind"] == "relation":
        return obj.company.name if getattr(obj, "company", None) else ""
    if name == "contact_email":
        return obj.contact.email if getattr(obj, "contact", None) else ""
    v = getattr(obj, name, "")
    return "" if v is None else v


def _export_cell(obj, field):
    v = _value(obj, field)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, Decimal):
        return str(v)
    return readers.safe_cell(v)


class ExportView(APIView):
    def get(self, request, resource):
        spec = _spec_or_404(resource)
        user = request.user
        if not user.sees_all:
            raise PermissionDenied("Only admins and managers can export.")
        fmt = "xlsx" if request.query_params.get("type") == "xlsx" else "csv"
        model = spec["model"]
        qs = _scoped(user, model)
        related = [r for r in ("company", "contact") if hasattr(model, r)]
        if related:
            qs = qs.select_related(*related)
        header = template_headers(spec)

        def rows():
            for obj in qs.iterator():
                yield [_export_cell(obj, f) for f in spec["fields"]]

        if fmt == "xlsx":
            from openpyxl import Workbook

            wb = Workbook(write_only=True)
            ws = wb.create_sheet(resource)
            ws.append(header)
            for r in rows():
                ws.append(r)
            buf = io.BytesIO()
            wb.save(buf)
            resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        else:
            resp = HttpResponse(content_type="text/csv; charset=utf-8")
            resp.write("\ufeff")  # BOM so Excel opens Arabic correctly
            w = csv.writer(resp)
            w.writerow(header)
            for r in rows():
                w.writerow(r)
        resp["Content-Disposition"] = f'attachment; filename="{resource}.{fmt}"'
        return resp

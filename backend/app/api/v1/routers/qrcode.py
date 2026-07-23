"""QR code generation for per-table ordering."""
import io
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentStaff, DB
from app.models.tenant import Branch, Tenant

router = APIRouter(prefix='/qrcode', tags=['qrcode'])


@router.get('/table/{branch_id}/{table_number}')
async def generate_table_qr(
    branch_id: UUID,
    table_number: int,
    staff: CurrentStaff,
    db: DB,
    base_url: str = Query('https://qrdine.app'),
):
    """Generate a QR code PNG for a specific table."""
    try:
        import qrcode
        from qrcode.image.pil import PilImage
    except ImportError:
        raise HTTPException(status_code=500, detail='qrcode package not installed. Run: pip install qrcode[pil]')

    result = await db.execute(
        select(Branch).where(Branch.id == branch_id, Branch.tenant_id == staff.tenant_id)
    )
    branch = result.scalar_one_or_none()
    if not branch:
        raise HTTPException(status_code=404, detail='Branch not found')

    result = await db.execute(select(Tenant).where(Tenant.id == staff.tenant_id))
    tenant = result.scalar_one()

    url = f'{base_url}/{tenant.slug}?branch={branch_id}&table={table_number}'

    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#0D6B56', back_color='white')

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type='image/png',
        headers={'Content-Disposition': f'inline; filename="qr-table-{table_number}.png"'},
    )


@router.get('/batch/{branch_id}')
async def generate_batch_qr_data(
    branch_id: UUID,
    staff: CurrentStaff,
    db: DB,
    base_url: str = Query('https://qrdine.app'),
):
    """Return QR URLs for all tables in a branch (frontend can render QR codes client-side)."""
    result = await db.execute(
        select(Branch).where(Branch.id == branch_id, Branch.tenant_id == staff.tenant_id)
    )
    branch = result.scalar_one_or_none()
    if not branch:
        raise HTTPException(status_code=404, detail='Branch not found')

    result = await db.execute(select(Tenant).where(Tenant.id == staff.tenant_id))
    tenant = result.scalar_one()

    tables = []
    for t in range(1, branch.table_count + 1):
        tables.append({
            'table_number': t,
            'url': f'{base_url}/{tenant.slug}?branch={branch_id}&table={t}',
        })

    return {'branch_name': branch.name, 'table_count': branch.table_count, 'tables': tables}

from fastapi import APIRouter

from app.api.v1.routers import (
    auth,
    onboarding,
    orders,
    menu,
    customers,
    loyalty,
    analytics,
    campaigns,
    payments,
    public,
    qrcode,
    settings,
    staff,
    webhooks,
)

api_router = APIRouter(prefix='/api/v1')

api_router.include_router(auth.router)
api_router.include_router(onboarding.router)
api_router.include_router(orders.router)
api_router.include_router(menu.router)
api_router.include_router(customers.router)
api_router.include_router(loyalty.router)
api_router.include_router(analytics.router)
api_router.include_router(campaigns.router)
api_router.include_router(payments.router)
api_router.include_router(public.router)
api_router.include_router(qrcode.router)
api_router.include_router(settings.router)
api_router.include_router(staff.router)
api_router.include_router(webhooks.router)

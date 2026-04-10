from .auth_routes import router as auth_router
from .restaurant_routes import router as restaurant_router
from .menu_routes import router as menu_router
from .order_routes import router as order_router
from .delivery_routes import router as delivery_router
from .delivery_partner_routes import router as delivery_partner_router

routers = [
    auth_router,
    restaurant_router,
    menu_router,
    order_router,
    delivery_router,
    delivery_partner_router,

]
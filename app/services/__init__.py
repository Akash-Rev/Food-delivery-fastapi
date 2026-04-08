from .auth_service import register_user, login_user
from .restaurant_service import create_restaurant, get_restaurant, get_all_restaurants, update_restaurant
from .menu_service import add_menu_item, get_menu, update_menu_item, delete_menu_item, upload_menu_image
from .order_service import place_order, get_order, get_customer_orders, get_restaurant_orders, update_order_status
from .delivery_service import get_delivery_status, update_delivery
from .delivery_partner_service import register_partner, update_location, toggle_availability, upload_license
from .review_service import submit_review, get_restaurant_reviews
from .promotion_service import create_promotion, validate_coupon, get_all_promotions
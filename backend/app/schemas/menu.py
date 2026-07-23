from uuid import UUID

from pydantic import BaseModel


class ModifierOptionRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    group_id: UUID
    name: str
    name_ar: str | None
    price_delta: float
    is_available: bool
    sort_order: int


class ModifierGroupRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    item_id: UUID
    name: str
    name_ar: str | None
    is_required: bool
    min_selections: int
    max_selections: int
    sort_order: int
    options: list[ModifierOptionRead]


class ItemCreate(BaseModel):
    category_id: UUID
    name: str
    name_ar: str | None = None
    description: str | None = None
    price: float
    calories: int | None = None
    sort_order: int = 0
    status: str = 'available'
    is_featured: bool = False
    is_new: bool = False
    is_vegetarian: bool = False
    is_vegan: bool = False
    allergens: list[str] = []
    points_multiplier: float = 1.0


class ItemUpdate(BaseModel):
    name: str | None = None
    name_ar: str | None = None
    description: str | None = None
    price: float | None = None
    status: str | None = None
    is_featured: bool | None = None
    sort_order: int | None = None
    image_url: str | None = None


class ItemRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    category_id: UUID
    name: str
    name_ar: str | None
    description: str | None
    image_url: str | None
    price: float
    calories: int | None
    sort_order: int
    status: str
    is_featured: bool
    is_new: bool
    is_vegetarian: bool
    is_vegan: bool
    allergens: list[str]
    points_multiplier: float
    modifier_groups: list[ModifierGroupRead] = []


class CategoryCreate(BaseModel):
    name: str
    name_ar: str | None = None
    description: str | None = None
    sort_order: int = 0
    is_visible: bool = True


class CategoryRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    name: str
    name_ar: str | None
    description: str | None
    image_url: str | None
    sort_order: int
    is_visible: bool
    available_from: str | None
    available_until: str | None
    items: list[ItemRead] = []

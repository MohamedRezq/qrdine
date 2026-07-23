// ============================================================
// QRDine — Shared TypeScript Types
// ============================================================

// ── Enums ─────────────────────────────────────────────────
export type TenantPlan = 'starter' | 'growth' | 'pro'
export type TenantStatus = 'active' | 'suspended' | 'cancelled' | 'trial'
export type OrderStatus = 'pending' | 'confirmed' | 'preparing' | 'ready' | 'served' | 'completed' | 'cancelled'
export type OrderChannel = 'qr_table' | 'pickup' | 'whatsapp' | 'kiosk' | 'waiter' | 'pos_offline'
export type PaymentMethod = 'card' | 'meeza' | 'vodafone_cash' | 'fawry' | 'cash' | 'loyalty_points' | 'mixed'
export type PaymentStatus = 'pending' | 'paid' | 'failed' | 'refunded'
export type CustomerTier = 'bronze' | 'silver' | 'gold' | 'platinum'
export type LoyaltyTransactionType = 'earn' | 'redeem' | 'expire' | 'adjust' | 'bonus' | 'referral'
export type CampaignType = 'sms' | 'whatsapp' | 'push'
export type CampaignStatus = 'draft' | 'scheduled' | 'sending' | 'sent' | 'failed'
export type StaffRole = 'owner' | 'manager' | 'cashier'
export type ItemStatus = 'available' | 'unavailable' | 'hidden'
export type PosProvider = 'foodics' | 'bim_pos' | 'standalone'
export type OfferTrigger = 'welcome' | 'birthday' | 'winback' | 'tier_upgrade' | 'manual' | 'double_points_day' | 'referral_bonus'

// ── Core Entities ─────────────────────────────────────────
export interface Tenant {
  id: string
  slug: string
  name: string
  name_ar?: string
  email: string
  phone?: string
  logo_url?: string
  cover_url?: string
  primary_color: string
  currency: string
  country_code: string
  timezone: string
  plan: TenantPlan
  status: TenantStatus
  pos_provider: PosProvider
  created_at: string
  updated_at: string
}

export interface Branch {
  id: string
  tenant_id: string
  name: string
  name_ar?: string
  slug: string
  address?: string
  phone?: string
  status: 'active' | 'inactive'
  operating_hours: Record<string, { open: string; close: string } | null>
  table_count: number
  ordering_enabled: boolean
  pickup_enabled: boolean
  kiosk_enabled: boolean
  whatsapp_enabled: boolean
  estimated_prep_time: number
  created_at: string
}

export interface Staff {
  id: string
  tenant_id: string
  branch_id?: string
  name: string
  email: string
  role: StaffRole
  is_active: boolean
  created_at: string
}

export interface Customer {
  id: string
  tenant_id: string
  phone: string
  phone_verified: boolean
  name?: string
  email?: string
  birth_date?: string
  language_pref: 'ar' | 'en'
  tier: CustomerTier
  points_balance: number
  total_points_earned: number
  total_orders: number
  total_spend: number
  first_order_at?: string
  last_order_at?: string
  referral_code?: string
  whatsapp_opted_in: boolean
  created_at: string
}

// ── Menu ──────────────────────────────────────────────────
export interface Category {
  id: string
  tenant_id: string
  name: string
  name_ar?: string
  description?: string
  image_url?: string
  sort_order: number
  is_visible: boolean
  available_from?: string
  available_until?: string
  items?: Item[]
}

export interface ModifierOption {
  id: string
  group_id: string
  name: string
  name_ar?: string
  price_delta: number
  is_available: boolean
  sort_order: number
}

export interface ModifierGroup {
  id: string
  item_id: string
  name: string
  name_ar?: string
  is_required: boolean
  min_selections: number
  max_selections: number
  sort_order: number
  options: ModifierOption[]
}

export interface Item {
  id: string
  tenant_id: string
  category_id: string
  name: string
  name_ar?: string
  description?: string
  image_url?: string
  price: number
  calories?: number
  sort_order: number
  status: ItemStatus
  is_featured: boolean
  is_new: boolean
  is_vegetarian: boolean
  is_vegan: boolean
  allergens: string[]
  points_multiplier: number
  modifier_groups?: ModifierGroup[]
}

// ── Orders ────────────────────────────────────────────────
export interface OrderItemModifier {
  option_id: string
  group_name: string
  option_name: string
  price_delta: number
}

export interface OrderItem {
  id: string
  order_id: string
  item_id?: string
  item_name: string
  item_name_ar?: string
  unit_price: number
  quantity: number
  total_price: number
  modifiers: OrderItemModifier[]
  notes?: string
}

export interface Order {
  id: string
  tenant_id: string
  branch_id: string
  customer_id?: string
  order_number: number
  channel: OrderChannel
  table_number?: string
  status: OrderStatus
  subtotal: number
  discount_amount: number
  tax_amount: number
  total: number
  payment_method?: PaymentMethod
  payment_status: PaymentStatus
  points_earned: number
  points_redeemed: number
  loyalty_discount: number
  customer_name?: string
  customer_phone?: string
  customer_notes?: string
  estimated_prep_minutes?: number
  rating?: number
  items: OrderItem[]
  confirmed_at?: string
  ready_at?: string
  served_at?: string
  created_at: string
  updated_at: string
}

// ── Loyalty ───────────────────────────────────────────────
export interface LoyaltyProgram {
  id: string
  tenant_id: string
  is_active: boolean
  program_name: string
  points_per_egp: number
  min_order_to_earn: number
  points_per_egp_redeem: number
  min_points_to_redeem: number
  max_redeem_percent: number
  points_expire_after_days: number
  silver_threshold: number
  gold_threshold: number
  platinum_threshold: number
  bronze_multiplier: number
  silver_multiplier: number
  gold_multiplier: number
  platinum_multiplier: number
}

export interface LoyaltyOffer {
  id: string
  tenant_id: string
  trigger: OfferTrigger
  name: string
  description?: string
  is_active: boolean
  discount_percent?: number
  discount_amount?: number
  bonus_points?: number
  valid_days_after_issue: number
  max_uses_per_customer: number
  trigger_days_inactive?: number
}

export interface CustomerOffer {
  id: string
  tenant_id: string
  customer_id: string
  offer_id: string
  code: string
  issued_at: string
  expires_at: string
  used_at?: string
  offer?: LoyaltyOffer
}

export interface LoyaltyTransaction {
  id: string
  tenant_id: string
  customer_id: string
  order_id?: string
  type: LoyaltyTransactionType
  points: number
  balance_after: number
  description?: string
  expires_at?: string
  created_at: string
}

// ── Campaigns ─────────────────────────────────────────────
export interface Campaign {
  id: string
  tenant_id: string
  name: string
  type: CampaignType
  status: CampaignStatus
  segment_config: Record<string, unknown>
  estimated_reach?: number
  message_body: string
  scheduled_at?: string
  sent_at?: string
  total_sent: number
  total_delivered: number
  total_converted: number
  conversion_revenue: number
  created_at: string
}

// ── Analytics ─────────────────────────────────────────────
export interface DailyAnalytics {
  date: string
  total_orders: number
  completed_orders: number
  gross_revenue: number
  avg_order_value: number
  orders_qr_table: number
  orders_pickup: number
  orders_whatsapp: number
  orders_kiosk: number
  loyalty_orders: number
  points_earned: number
  points_redeemed: number
  new_customers: number
  returning_customers: number
}

export interface LoyaltyROI {
  period: string
  total_loyalty_orders: number
  loyalty_order_percent: number
  revenue_from_loyalty_customers: number
  revenue_from_non_loyalty: number
  loyalty_aov: number
  non_loyalty_aov: number
  aov_lift_percent: number
  points_issued: number
  points_redeemed: number
  redemption_rate: number
  discount_given: number
  incremental_revenue: number
  loyalty_roi: number
  new_enrollments: number
}

// ── API Helpers ───────────────────────────────────────────
export interface PaginatedResponse<T> {
  data: T[]
  pagination: {
    page: number
    per_page: number
    total: number
    total_pages: number
    has_next: boolean
    has_prev: boolean
  }
}

export interface ApiError {
  type: string
  title: string
  status: number
  detail: string
  errors?: Record<string, string>
}

// ── Cart (Frontend Only) ──────────────────────────────────
export interface CartModifier {
  option_id: string
  option_name: string
  group_name: string
  price_delta: number
}

export interface CartItem {
  item_id: string
  item_name: string
  item_name_ar?: string
  unit_price: number
  quantity: number
  modifiers: CartModifier[]
  notes?: string
}

export interface Cart {
  tenant_id: string
  branch_id: string
  channel: OrderChannel
  table_number?: string
  items: CartItem[]
  loyalty_points_to_redeem: number
  offer_code?: string
}

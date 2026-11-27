// Placeholder data for the UI layout. Field names follow the ENSF 608 entities
// (Listing, Product, Inventory, Promotion, Order, Notification, Report) so swapping
// these for API calls only touches the market store.

export type Category = 'Vegetables' | 'Fruit' | 'Bakery' | 'Preserves'

export type OrderStatus = 'placed' | 'reserved' | 'completed' | 'cancelled' | 'expired' | 'payment-failed'

export type Severity = 'neutral' | 'good' | 'warning' | 'critical'

// Database structure for listing. Establishes the template
export interface Product {
    "id": number
    "sellerUserId": number,
    "name": string,
    "description": string,
    "category": string,
    "isActive": true,
    "createdAt": string,
    "listingId": number,
    "price": string,
    "discountPercent": string,
    "salePrice": string,
    "unit": string,
    "quantityAvailable": string,
    "bestBefore"?: string | null,
    "quantityReserved": string,
    // Where the product is picked up (included in product lists).
    "storeName"?: string | null,
    "storeCity"?: string | null,
    "storeProvince"?: string | null
}

export interface OrderPayment {
  method: 'card' | 'pickup'
  status: 'pending' | 'paid' | 'declined' | 'refunded' | 'cancelled' | 'pay_at_pickup'
  cardBrand: string | null
  cardLast4: string | null
  failureReason: string | null
}

export interface Order {
  orderId: number
  buyerName: string
  buyerUserId: number
  storeId: number
  totalAmount: string
  items: OrderItem[]
  status: string
  statusReason: string
  createdAt: string
  updatedAt: string
  reservedAt: string | null
  reservationExpiresAt: string | null
  // Missing for orders placed before payments were recorded.
  payment?: OrderPayment | null
}

export type ItemRequest = {
  id: number
  buyerUserId: number
  itemName: string
  description: string
  quantity: number
  unit: string
  maxUnitPrice: number
  status: string
  createdAt: string
  updatedAt: string
}

export interface OrderItem {
  productId: number
  productName: string
  quantity: string
  unitPrice: string
  unit: string
  lineTotal: string
}

/** Kilograms of a seller's produce by outcome, per month. */
export interface MonthlyProduce {
  month: string // ISO year-month, e.g. "2026-01"
  sold: number // sold at full price
  discounted: number // sold with a near-expiry promotion
  disposed: number // expired before it sold (wastage)
}

export interface MonthlyOrders {
  month: string
  orders: number
  revenue: number
}

export interface SellerRevenue {
  storeName: string
  revenue: number
  orders: number
}

export interface CategoryWaste {
  category: Category
  kg: number
}

// Matches GET /api/notifications and the live stream (GET /api/notifications/stream).
export interface Notification {
  notificationId: number
  type: string // event that produced it, e.g. OrderPlaced
  title: string
  message: string
  link: string | null // page to open, e.g. /buyer
  timestamp: string // ISO datetime, UTC
  severity: Severity
  isRead: boolean // Notification.IsRead in the ENSF 608 design
}

// Mirrors the `users` table (id, username, email, role, is_active, created_at) plus
// what the admin pages show. isAdmin is front-end only until the backend has the role.
export interface UserRecord {
  id: number
  username: string
  email: string | null
  role: 'buyer' | 'seller'
  isAdmin: boolean
  isActive: boolean
  createdAt: string // ISO date
  storeName?: string // sellers only
  orders: number
  spent: number // CAD, buyers' completed orders
}

export const CATEGORIES: Category[] = ['Vegetables', 'Fruit', 'Bakery', 'Preserves']


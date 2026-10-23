// Placeholder data for the UI layout. Field names follow the ENSF 608 entities
// (Listing, Product, Inventory, Promotion, Order, Notification, Report) so swapping
// these for API calls only touches the market store.

export type Category = 'Vegetables' | 'Fruit' | 'Bakery' | 'Preserves'

export type OrderStatus = 'placed' | 'reserved' | 'completed' | 'cancelled' | 'payment-failed'

export type Severity = 'neutral' | 'good' | 'warning' | 'critical'

// The first five fields match the `listings` table and GET /api/listings.
// The rest are planned columns the UI already uses.
export interface Listing {
  id: number
  product: string
  price: number // per unit, CAD
  unit: string
  quantity: number
  title: string
  description: string
  category: Category
  storeName: string
  bestBefore: string // ISO date; produce past this date is disposed
  discountPercent?: number // from Promotion.DiscountValue
  createdAt: string // ISO datetime
}

export interface Order {
  orderId: number
  orderDate: string // ISO date
  buyerName: string
  storeName: string
  items: string
  totalAmount: number
  status: OrderStatus
  delivery: 'Pickup' | 'Delivery'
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

export interface Notification {
  notificationId: number
  type: string // event that produced it, e.g. OrderPlaced
  message: string
  timestamp: string // ISO datetime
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

export const SELLER_STORE = 'Green Acres Farm'

export const listings: Listing[] = [
  {
    id: 1,
    title: 'Heirloom tomatoes',
    description: 'Mixed varieties picked this week.',
    product: 'Tomatoes',
    category: 'Vegetables',
    price: 6.5,
    unit: 'kg',
    storeName: 'Green Acres Farm',
    quantity: 14,
    bestBefore: '2026-10-13',
    discountPercent: 25,
    createdAt: '2026-10-10T16:20:00',
  },
  {
    id: 2,
    title: 'Honeycrisp apples',
    description: 'Crisp and sweet, great for snacking.',
    product: 'Apples',
    category: 'Fruit',
    price: 4.25,
    unit: 'kg',
    storeName: 'Prairie Orchard',
    quantity: 40,
    bestBefore: '2026-10-30',
    createdAt: '2026-10-08T09:10:00',
  },
  {
    id: 4,
    title: 'Sourdough loaf',
    description: 'Baked this morning with local flour.',
    product: 'Sourdough',
    category: 'Bakery',
    price: 8,
    unit: 'loaf',
    storeName: 'Bow River Bakery',
    quantity: 6,
    bestBefore: '2026-10-12',
    discountPercent: 30,
    createdAt: '2026-10-11T07:30:00',
  },
  {
    id: 5,
    title: 'Rainbow carrots',
    description: 'Bunches with tops, unwashed.',
    product: 'Carrots',
    category: 'Vegetables',
    price: 3.5,
    unit: 'bunch',
    storeName: 'Green Acres Farm',
    quantity: 30,
    bestBefore: '2026-10-25',
    createdAt: '2026-10-09T11:00:00',
  },
  {
    id: 6,
    title: 'Saskatoon berry jam',
    description: 'Small batch, low sugar.',
    product: 'Jam',
    category: 'Preserves',
    price: 9.5,
    unit: 'jar',
    storeName: 'Prairie Orchard',
    quantity: 18,
    bestBefore: '2027-06-01',
    createdAt: '2026-10-05T14:00:00',
  },
  {
    id: 7,
    title: 'Baby spinach',
    description: 'Tender leaves, triple washed.',
    product: 'Spinach',
    category: 'Vegetables',
    price: 5,
    unit: 'bag',
    storeName: 'Green Acres Farm',
    quantity: 9,
    bestBefore: '2026-10-12',
    discountPercent: 40,
    createdAt: '2026-10-10T08:15:00',
  },
]

export const orders: Order[] = [
  {
    orderId: 1048,
    orderDate: '2026-10-11',
    buyerName: 'Priya S.',
    storeName: 'Green Acres Farm',
    items: 'Tomatoes 2 kg, Spinach 1 bag',
    totalAmount: 14.75,
    status: 'placed',
    delivery: 'Pickup',
  },
  {
    orderId: 1047,
    orderDate: '2026-10-10',
    buyerName: 'Marcus L.',
    storeName: 'Bow River Bakery',
    items: 'Sourdough 2 loaves',
    totalAmount: 11.2,
    status: 'reserved',
    delivery: 'Pickup',
  },
  {
    orderId: 1046,
    orderDate: '2026-10-10',
    buyerName: 'Aisha K.',
    storeName: 'Prairie Orchard',
    items: 'Apples 3 kg, Jam 1 jar',
    totalAmount: 22.25,
    status: 'payment-failed',
    delivery: 'Delivery',
  },
  {
    orderId: 1044,
    orderDate: '2026-10-09',
    buyerName: 'Priya S.',
    storeName: 'Green Acres Farm',
    items: 'Carrots 3 bunches',
    totalAmount: 10.5,
    status: 'completed',
    delivery: 'Delivery',
  },
  {
    orderId: 1043,
    orderDate: '2026-10-08',
    buyerName: 'Chen W.',
    storeName: 'Prairie Orchard',
    items: 'Apples 5 kg',
    totalAmount: 21.25,
    status: 'cancelled',
    delivery: 'Pickup',
  },
]

export const sellerProduce: MonthlyProduce[] = [
  { month: '2026-05', sold: 310, discounted: 20, disposed: 64 },
  { month: '2026-06', sold: 420, discounted: 35, disposed: 58 },
  { month: '2026-07', sold: 515, discounted: 48, disposed: 51 },
  { month: '2026-08', sold: 560, discounted: 66, disposed: 40 },
  { month: '2026-09', sold: 480, discounted: 72, disposed: 31 },
  { month: '2026-10', sold: 455, discounted: 80, disposed: 24 },
]

export const sellerRevenue: number[] = [1680, 2290, 2810, 3120, 2760, 2650] // CAD, same months

export const platformOrders: MonthlyOrders[] = [
  { month: '2026-05', orders: 112, revenue: 3980 },
  { month: '2026-06', orders: 168, revenue: 5870 },
  { month: '2026-07', orders: 214, revenue: 7420 },
  { month: '2026-08', orders: 241, revenue: 8310 },
  { month: '2026-09', orders: 226, revenue: 7790 },
  { month: '2026-10', orders: 98, revenue: 3410 }, // month to date
]

export const topSellers: SellerRevenue[] = [
  { storeName: 'Green Acres Farm', revenue: 2650, orders: 71 },
  { storeName: 'Prairie Orchard', revenue: 2140, orders: 58 },
  { storeName: 'Bow River Bakery', revenue: 1290, orders: 49 },
]

export const wasteByCategory: CategoryWaste[] = [
  { category: 'Vegetables', kg: 46 },
  { category: 'Bakery', kg: 31 },
  { category: 'Fruit', kg: 22 },
  { category: 'Preserves', kg: 2 },
]

export const notifications: Notification[] = [
  {
    notificationId: 9,
    type: 'OrderPlaced',
    message: 'Priya S. ordered 2 kg of tomatoes and 1 bag of spinach for pickup.',
    timestamp: '2026-10-11T09:12:00',
    severity: 'good',
    isRead: false,
  },
  {
    notificationId: 8,
    type: 'ListingDiscount',
    message: 'Spinach is 40% off because it is 1 day from its best-before date.',
    timestamp: '2026-10-11T07:00:00',
    severity: 'neutral',
    isRead: false,
  },
  {
    notificationId: 7,
    type: 'PaymentFailed',
    message: 'Payment for order #1046 failed. Reserved stock was returned to inventory.',
    timestamp: '2026-10-10T17:40:00',
    severity: 'critical',
    isRead: true,
  },
  {
    notificationId: 6,
    type: 'ProduceDisposed',
    message: '3 kg of lettuce passed its best-before date and was removed from inventory.',
    timestamp: '2026-10-10T06:00:00',
    severity: 'warning',
    isRead: true,
  },
]

// Fixed "today" so the sample best-before dates always look the same in demos.
export const DEMO_TODAY = '2026-10-11'

export const users: UserRecord[] = [
  {
    id: 1,
    username: 'marketadmin',
    email: 'admin@farmersmarket.ca',
    role: 'buyer',
    isAdmin: true,
    isActive: true,
    createdAt: '2026-05-01',
    orders: 0,
    spent: 0,
  },
  {
    id: 2,
    username: 'greenacres',
    email: 'hello@greenacres.ca',
    role: 'seller',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-05-03',
    storeName: 'Green Acres Farm',
    orders: 71,
    spent: 0,
  },
  {
    id: 3,
    username: 'prairieorchard',
    email: 'orders@prairieorchard.ca',
    role: 'seller',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-05-04',
    storeName: 'Prairie Orchard',
    orders: 58,
    spent: 0,
  },
  {
    id: 4,
    username: 'bowriverbakery',
    email: null,
    role: 'seller',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-05-10',
    storeName: 'Bow River Bakery',
    orders: 49,
    spent: 0,
  },
  {
    id: 5,
    username: 'priya',
    email: 'priya@example.ca',
    role: 'buyer',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-06-02',
    orders: 14,
    spent: 186.4,
  },
  {
    id: 6,
    username: 'marcus',
    email: 'marcus@example.ca',
    role: 'buyer',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-06-15',
    orders: 9,
    spent: 102.75,
  },
  {
    id: 7,
    username: 'aisha',
    email: null,
    role: 'buyer',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-07-21',
    orders: 6,
    spent: 71.3,
  },
  {
    id: 8,
    username: 'tom',
    email: 'tom@example.ca',
    role: 'buyer',
    isAdmin: false,
    isActive: true,
    createdAt: '2026-08-08',
    orders: 11,
    spent: 129.9,
  },
  {
    id: 9,
    username: 'chen',
    email: 'chen@example.ca',
    role: 'buyer',
    isAdmin: false,
    isActive: false,
    createdAt: '2026-09-12',
    orders: 2,
    spent: 21.25,
  },
]

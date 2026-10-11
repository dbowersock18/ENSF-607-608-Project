// Placeholder data for the UI layout. Field names follow the ENSF 608 entities
// (Listing, Product, Inventory, Promotion, Order, Notification, Report) so swapping
// these for API calls only touches the market store.

export type Category = 'Vegetables' | 'Fruit' | 'Dairy & eggs' | 'Bakery' | 'Preserves'

export type OrderStatus = 'placed' | 'reserved' | 'completed' | 'cancelled' | 'payment-failed'

export type Severity = 'neutral' | 'good' | 'warning' | 'critical'

export interface Listing {
  listingId: number
  title: string
  description: string
  productName: string
  category: Category
  price: number // per unit, CAD
  unit: string
  storeName: string
  quantityAvailable: number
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
}

export const CATEGORIES: Category[] = ['Vegetables', 'Fruit', 'Dairy & eggs', 'Bakery', 'Preserves']

export const SELLER_STORE = 'Green Acres Farm'

export const listings: Listing[] = [
  {
    listingId: 1,
    title: 'Heirloom tomatoes',
    description: 'Mixed varieties picked this week.',
    productName: 'Tomatoes',
    category: 'Vegetables',
    price: 6.5,
    unit: 'kg',
    storeName: 'Green Acres Farm',
    quantityAvailable: 14,
    bestBefore: '2026-10-13',
    discountPercent: 25,
    createdAt: '2026-10-10T16:20:00',
  },
  {
    listingId: 2,
    title: 'Honeycrisp apples',
    description: 'Crisp and sweet, great for snacking.',
    productName: 'Apples',
    category: 'Fruit',
    price: 4.25,
    unit: 'kg',
    storeName: 'Prairie Orchard',
    quantityAvailable: 40,
    bestBefore: '2026-10-30',
    createdAt: '2026-10-08T09:10:00',
  },
  {
    listingId: 3,
    title: 'Free-range eggs',
    description: 'From pasture-raised hens.',
    productName: 'Eggs',
    category: 'Dairy & eggs',
    price: 7,
    unit: 'dozen',
    storeName: 'Sunrise Hens',
    quantityAvailable: 22,
    bestBefore: '2026-10-24',
    createdAt: '2026-10-10T18:45:00',
  },
  {
    listingId: 4,
    title: 'Sourdough loaf',
    description: 'Baked this morning with local flour.',
    productName: 'Sourdough',
    category: 'Bakery',
    price: 8,
    unit: 'loaf',
    storeName: 'Bow River Bakery',
    quantityAvailable: 6,
    bestBefore: '2026-10-12',
    discountPercent: 30,
    createdAt: '2026-10-11T07:30:00',
  },
  {
    listingId: 5,
    title: 'Rainbow carrots',
    description: 'Bunches with tops, unwashed.',
    productName: 'Carrots',
    category: 'Vegetables',
    price: 3.5,
    unit: 'bunch',
    storeName: 'Green Acres Farm',
    quantityAvailable: 30,
    bestBefore: '2026-10-25',
    createdAt: '2026-10-09T11:00:00',
  },
  {
    listingId: 6,
    title: 'Saskatoon berry jam',
    description: 'Small batch, low sugar.',
    productName: 'Jam',
    category: 'Preserves',
    price: 9.5,
    unit: 'jar',
    storeName: 'Prairie Orchard',
    quantityAvailable: 18,
    bestBefore: '2027-06-01',
    createdAt: '2026-10-05T14:00:00',
  },
  {
    listingId: 7,
    title: 'Baby spinach',
    description: 'Tender leaves, triple washed.',
    productName: 'Spinach',
    category: 'Vegetables',
    price: 5,
    unit: 'bag',
    storeName: 'Green Acres Farm',
    quantityAvailable: 9,
    bestBefore: '2026-10-12',
    discountPercent: 40,
    createdAt: '2026-10-10T08:15:00',
  },
  {
    listingId: 8,
    title: 'Plain yogurt',
    description: 'Whole milk, cultured on the farm.',
    productName: 'Yogurt',
    category: 'Dairy & eggs',
    price: 6,
    unit: 'tub',
    storeName: 'Sunrise Hens',
    quantityAvailable: 12,
    bestBefore: '2026-10-19',
    createdAt: '2026-10-07T10:30:00',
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
    orderId: 1045,
    orderDate: '2026-10-09',
    buyerName: 'Tom R.',
    storeName: 'Sunrise Hens',
    items: 'Eggs 2 dozen',
    totalAmount: 14,
    status: 'completed',
    delivery: 'Pickup',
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
  {
    orderId: 1042,
    orderDate: '2026-10-07',
    buyerName: 'Marcus L.',
    storeName: 'Sunrise Hens',
    items: 'Yogurt 2 tubs',
    totalAmount: 12,
    status: 'completed',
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
  { storeName: 'Sunrise Hens', revenue: 1720, orders: 64 },
  { storeName: 'Bow River Bakery', revenue: 1290, orders: 49 },
  { storeName: 'Foothills Dairy', revenue: 860, orders: 23 },
]

export const wasteByCategory: CategoryWaste[] = [
  { category: 'Vegetables', kg: 46 },
  { category: 'Bakery', kg: 31 },
  { category: 'Fruit', kg: 22 },
  { category: 'Dairy & eggs', kg: 12 },
  { category: 'Preserves', kg: 2 },
]

export const notifications: Notification[] = [
  {
    notificationId: 9,
    type: 'OrderPlaced',
    message: 'Priya S. ordered 2 kg of tomatoes and 1 bag of spinach for pickup.',
    timestamp: '2026-10-11T09:12:00',
    severity: 'good',
  },
  {
    notificationId: 8,
    type: 'ListingDiscount',
    message: 'Spinach is 40% off because it is 1 day from its best-before date.',
    timestamp: '2026-10-11T07:00:00',
    severity: 'neutral',
  },
  {
    notificationId: 7,
    type: 'PaymentFailed',
    message: 'Payment for order #1046 failed. Reserved stock was returned to inventory.',
    timestamp: '2026-10-10T17:40:00',
    severity: 'critical',
  },
  {
    notificationId: 6,
    type: 'ProduceDisposed',
    message: '3 kg of lettuce passed its best-before date and was removed from inventory.',
    timestamp: '2026-10-10T06:00:00',
    severity: 'warning',
  },
]

// Fixed "today" so the sample best-before dates always look the same in demos.
export const DEMO_TODAY = '2026-10-11'

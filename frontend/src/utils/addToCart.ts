import { useMarketStore, type AddToCartResult } from '@/stores/market'
import { useToastStore } from '@/stores/toasts'

// Add one unit to the cart and tell the buyer if it could not be added. Used by the
// marketplace's "Add to cart" buttons and the cart page's "+" buttons, so both explain a
// sold-out product the same way. Success is shown on the button itself, not as a toast.
export async function addToCartWithFeedback(listingId: number): Promise<AddToCartResult> {
  const result = await useMarketStore().addToCart(listingId)
  const toasts = useToastStore()

  if (result.status === 'error') {
    toasts.show('Cart unavailable', result.message, 'warning')
  } else if (result.status === 'sold-out') {
    toasts.show(
      'No longer available',
      `Sorry, ${result.name} has sold out or is no longer for sale.`,
      'warning',
    )
  } else if (result.status === 'limit') {
    toasts.show(
      'No more in stock',
      `Only ${result.available} ${result.unit} of ${result.name} available, and it's all in your cart.`,
      'warning',
    )
  }
  return result
}

import { createSeller, createListing } from '../support/commands'

describe('Shopping cart', () => {
  let productName: string
  beforeEach(() => {
    // Prevent requests outside the isolated E2E backend.
    cy.intercept(
      { pathname: '/api/**', middleware: true },
      (req) => {
        if (new URL(req.url).origin !== 'http://127.0.0.1:8001') {
          req.destroy()
          throw new Error(`Unsafe API request blocked: ${req.url}`)
        }
            }
    )

    // Prepare a fresh product before each test.
    createSeller().then((seller) => {
      createListing(
        seller.token,
        seller.storeId,
        'Carrot',
        2.50,
        6
      ).then((product) => {
        productName = product.productName
      })
    })
  })

  it('E2E-11: updates cart quantities and calculates totals correctly', () => {
    // Open the marketplace and search for Carrot.
    cy.visit('/')
    cy.get('input[type="search"]').type(productName)

    // Add Carrot to the cart.
    cy.contains('h2', productName)
      .closest('.product')
      .contains('button', 'Add to cart')
      .click()

    // Open the shopping cart.
    cy.get('a.cart[href="/cart"]').click()
    cy.location('pathname').should('eq', '/cart')

    // Verify the initial product and price.
    cy.contains('h2', 'Your cart').should('be.visible')
    cy.contains('.item', productName).should('be.visible')
    cy.get('.unit-price').should('contain.text', '$2.50')
    cy.get('.qty span').should('have.text', '1')
    cy.get('.line-total').should('have.text', '$2.50')

    // Increase quantity to 2 kg.
    cy.get('button[aria-label="Increase"]').click()
    cy.get('.qty span').should('have.text', '2')
    cy.get('.line-total').should('have.text', '$5.00')
    cy.contains('.summary dt', /^Subtotal$/)
      .next('dd').should('have.text', '$5.00')
    cy.get('.summary .total dd').should('have.text', '$5.00')

    // Increase quantity to 3 kg.
    cy.get('button[aria-label="Increase"]').click()
    cy.get('.qty span').should('have.text', '3')
    cy.get('.line-total').should('have.text', '$7.50')
    cy.get('.summary .total dd').should('have.text', '$7.50')

    // Decrease quantity to 2 kg.
    cy.get('button[aria-label="Decrease"]').click()
    cy.get('.qty span').should('have.text', '2')
    cy.get('.line-total').should('have.text', '$5.00')
    cy.get('.summary .total dd').should('have.text', '$5.00')

        // Remove the product.
    cy.get('button.remove').click()
    cy.contains('h2', 'Your cart is empty').should('be.visible')
  })

  it('E2E-01: prevents cart quantity from exceeding available stock', () => {
    // Search for Carrot.
    cy.visit('/')
    cy.get('input[type="search"]').type(productName)

    // Verify available stock and add product.
    cy.contains('h2', productName)
      .closest('.product')
      .within(() => {
        cy.contains('6 kg available').should('be.visible')
        cy.contains('button', 'Add to cart').click()
      })

    // Open shopping cart.
    cy.get('a.cart[href="/cart"]').click()
    cy.location('pathname').should('eq', '/cart')

    // Verify initial quantity.
    cy.get('.qty span').should('have.text', '1')

    // Increase quantity to 5 kg.
    for (let i = 0; i < 4; i++) {
      cy.get('button[aria-label="Increase"]').click()
    }

    // Verify quantity below the stock limit.
    cy.get('.qty span').should('have.text', '5')
    cy.get('button[aria-label="Increase"]').should('be.enabled')

    // Increase quantity to the maximum available stock.
    cy.get('button[aria-label="Increase"]').click()
    cy.get('.qty span').should('have.text', '6')

    // Attempt to exceed the available stock.
    cy.get('button[aria-label="Increase"]').click()

    // Verify the warning and that the quantity remains unchanged.
    cy.contains('No more in stock').should('be.visible')
    cy.get('.qty span').should('have.text', '6')
    cy.get('.line-total').should('have.text', '$15.00')
    cy.get('.summary .total dd').should('have.text', '$15.00')

    // Decrease quantity and verify the restriction is removed.
    cy.get('button[aria-label="Decrease"]').click()
    cy.get('.qty span').should('have.text', '5')
    cy.get('button[aria-label="Increase"]').should('be.enabled')

    // Remove product.
    cy.get('button.remove').click()
    cy.contains('h2', 'Your cart is empty').should('be.visible')
  })
})
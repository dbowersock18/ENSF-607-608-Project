import { createSeller, createBuyer, loginAs } from '../support/commands'

describe('Seller listings', () => {
  beforeEach(() => {
    cy.viewport(1440, 900)

    // Prevent requests to the development backend.
    cy.intercept(
      { pathname: '/api/**', middleware: true },
      (req) => {
        if (new URL(req.url).origin !== 'http://127.0.0.1:8001') {
          req.destroy()
          throw new Error(`Unsafe API request blocked: ${req.url}`)
        }
      }
    )
  })

  it('E2E-SELLER-001 and E2E-03: publishes, edits and browses a listing', () => {
    const suffix = Date.now()
    const listingTitle = `E2E Listing ${suffix}`
    const productName = `E2E Carrots ${suffix}`

        // E2E-SELLER-001: Create a seller and log in.
    createSeller().then((seller) => {
      loginAs(seller.username)
    })

    // Open the listing creation form.
    cy.visit('/seller')
    cy.get('a[href="/NewListing"]').click()
    cy.location('pathname').should('eq', '/NewListing')

    // Enter listing information.
    cy.get('input[placeholder="e.g. Weekly Harvest Bundle"]')
      .type(listingTitle)

    cy.get('textarea[placeholder="Describe this listing"]')
      .type('Fresh produce for E2E testing')

    // Enter product information.
    cy.get('.product-card').within(() => {
      cy.get('input[placeholder="e.g. Tomatoes"]')
        .type(productName)

      cy.get('textarea')
        .type('Fresh carrots for E2E testing')

      cy.contains('label', 'Category')
        .find('select').select('Vegetables')

      cy.contains('label', 'Price ($)')
        .find('input').clear().type('4.50')

      cy.contains('label', 'Unit')
        .find('select').select('kg')

      cy.contains('label', 'Quantity')
        .find('input').clear().type('10')
    })

    // Publish the listing.
    cy.intercept('POST', '**/api/listings').as('publishListing')

    cy.contains('button', 'Publish listing').click()

    cy.wait('@publishListing').then(({ response }) => {
      expect(response?.statusCode).to.be.oneOf([200, 201])
    })

    cy.get('.success-message')
      .should('contain.text', 'Listing submitted successfully.')

    // Return to the seller dashboard.
    cy.contains('a', 'Back to dashboard').click()

    // Verify the listing and open its editor.
    cy.contains('.listings-table tbody td', listingTitle, {
      timeout: 20000
    })
      .closest('tr')
      .within(() => {
        cy.get('.status-badge').should('have.text', 'Active')
        cy.contains('button', 'Edit').click()
      })

    // Update the product price.
    cy.get('.listing-editor').within(() => {
      cy.get('.product-edit-row').within(() => {
        cy.contains('label', 'Price')
          .find('input')
          .should('have.value', '4.5')
          .clear()
          .type('5.00')
      })

      cy.contains('button', 'Save Changes').click()
    })

    // Wait for the save operation to close the editor.
    cy.get('.listing-editor', { timeout: 20000 })
      .should('not.exist')

    // Reload and verify the updated price persists.
    cy.reload()

    cy.contains('.listings-table tbody td', listingTitle, {
      timeout: 20000
    })
      .closest('tr')
      .contains('button', 'Edit')
      .click()

    cy.get('.listing-editor').within(() => {
      cy.get('.product-edit-row').within(() => {
        cy.contains('label', 'Price')
          .find('input')
          .should('have.value', '5')
      })

      cy.contains('button', 'Close').click()
    })

        // E2E-03: Create a buyer and switch to the buyer account.
    createBuyer().then((buyer) => {
      loginAs(buyer.username)
    })

    // Verify that the buyer's saved cart has finished loading.
    cy.visit('/cart')
    cy.contains('h2', 'Your cart is empty', {
      timeout: 20000
    }).should('be.visible')

    // Return to the marketplace without reloading the application.
    cy.contains('a', 'Continue shopping').click()
    cy.location('pathname').should('eq', '/')

    // Search for the newly published product.
    cy.get('input[type="search"]').type(productName)

    // Verify the product and updated price.
    cy.contains('.product h2', productName, {
      timeout: 20000
    })
      .closest('.product')
      .within(() => {
        cy.root().should('contain.text', '$5.00')
        cy.root().should('contain.text', 'Vegetables')
        cy.root().should('contain.text', 'Fresh carrots for E2E testing')
        cy.contains('button', 'Add to cart').click()

        // Verify the product has been added before navigating.
        cy.get('.in-cart').should('have.text', '1')
      })

    // Verify the product was added to the cart.
    cy.get('a.cart[href="/cart"]').click()
    cy.location('pathname').should('eq', '/cart')

    cy.contains('.item', productName).should('be.visible')
    cy.get('.qty span').should('have.text', '1')
    cy.get('.summary .total dd').should('have.text', '$5.00')
  })
})
import {
  createSeller,
  createBuyer,
  createListing,
  loginAs
} from '../support/commands'

describe('Product promotions', () => {
  let sellerUsername: string
  let buyerUsername: string
  let productName: string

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

    // Create a seller and a fresh product.
    createSeller().then((seller) => {
      sellerUsername = seller.username

      createListing(
        seller.token,
        seller.storeId,
        'Carrots',
        5.00,
        10
      ).then((product) => {
        productName = product.productName
      })
    })

    // Create a buyer.
    createBuyer().then((buyer) => {
      buyerUsername = buyer.username
    })
  })

  it('E2E-07 and E2E-08: applies and deactivates a product promotion', () => {
    // E2E-07: Log in as seller and create a promotion.
    loginAs(sellerUsername)
    cy.visit('/seller')

    cy.contains('.inventory-table tbody td', productName, {
      timeout: 20000
    })
      .closest('tr')
      .within(() => {
        cy.root().should('contain.text', '$5.00')

        cy.get('.promotion-inactive')
          .should('contain.text', 'No active promotion')

        cy.get('.promotion-input input')
          .clear()
          .type('20')

        cy.contains('button', 'Create').click()

        cy.get('.promotion-active', { timeout: 20000 })
          .should('contain.text', '20% off')
      })

    // Switch to the buyer account.
    loginAs(buyerUsername)

    // Verify the discounted marketplace price.
    cy.visit('/')
    cy.get('input[type="search"]').type(productName)

    cy.contains('.product h2', productName, {
      timeout: 20000
    })
      .closest('.product')
      .within(() => {
        cy.get('.sale-badge')
          .should('contain.text', '20% off')

        cy.root().should('contain.text', '$4.00')
      })

    // Verify the discounted price in the product API.
    cy.request('http://127.0.0.1:8001/api/products')
      .then(({ body }) => {
        const product = body.find(
          (p: { name: string }) => p.name === productName
        )

        expect(product).to.exist
        expect(Number(product.price)).to.eq(5)
        expect(Number(product.discountPercent)).to.eq(20)
        expect(Number(product.salePrice)).to.eq(4)
      })

    // E2E-08: Switch back to seller and deactivate.
    loginAs(sellerUsername)
    cy.visit('/seller')

    cy.contains('.inventory-table tbody td', productName, {
      timeout: 20000
    })
      .closest('tr')
      .within(() => {
        cy.get('.promotion-active')
          .should('contain.text', '20% off')

        cy.contains('button', 'Deactivate').click()

        cy.get('.promotion-inactive', { timeout: 20000 })
          .should('contain.text', 'No active promotion')
      })

    // Switch to buyer and verify original price.
    loginAs(buyerUsername)
    cy.visit('/')

    cy.get('input[type="search"]').type(productName)

    cy.contains('.product h2', productName, {
      timeout: 20000
    })
      .closest('.product')
      .within(() => {
        cy.get('.sale-badge').should('not.exist')
        cy.root().should('contain.text', '$5.00')
      })

    // Verify the promotion is no longer applied by the API.
    cy.request('http://127.0.0.1:8001/api/products')
      .then(({ body }) => {
        const product = body.find(
          (p: { name: string }) => p.name === productName
        )

        expect(product).to.exist
        expect(Number(product.discountPercent)).to.eq(0)
        expect(Number(product.salePrice)).to.eq(5)
        expect(Number(product.quantityAvailable)).to.eq(10)
      })
  })
})
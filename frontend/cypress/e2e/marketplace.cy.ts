import { createSeller, createListing } from '../support/commands'

describe('Marketplace', () => {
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
  })

    it('E2E-04: searches products and verifies product details', () => {
    createSeller().then((seller) => {
      createListing(
        seller.token, seller.storeId, 'Carrot', 2.50, 6
      ).then((carrot) => {
        createListing(
          seller.token, seller.storeId, 'Tomato', 3.00, 20
        ).then((tomato) => {

          // Open the marketplace.
          cy.visit('/')
          cy.contains('h1', 'Marketplace').should('be.visible')

          // Search for Carrot.
          cy.get('input[type="search"]').type(carrot.productName)

          // Verify the product details.
          cy.contains('h2', carrot.productName)
            .closest('.product')
            .within(() => {
              cy.contains('Vegetables').should('be.visible')
              cy.contains('Fresh Carrot for E2E testing').should('be.visible')
              cy.contains('$2.50').should('be.visible')
              cy.contains('6 kg available').should('be.visible')
            })

          // Verify that unrelated products are filtered out.
          cy.contains('h2', tomato.productName).should('not.exist')

          // Search for Tomato.
          cy.get('input[type="search"]').clear().type(tomato.productName)

          cy.contains('h2', tomato.productName)
            .closest('.product')
            .within(() => {
              cy.contains('$3.00').should('be.visible')
              cy.contains('20 kg available').should('be.visible')
            })

          cy.contains('h2', carrot.productName).should('not.exist')

          // Search for a nonexistent product.
          cy.get('input[type="search"]').clear().type('NonexistentProduce123')
          cy.contains('No listings match your search.').should('be.visible')

          // Clear the search and verify products return.
          cy.get('input[type="search"]').clear()
          cy.contains('h2', carrot.productName).should('be.visible')
          cy.contains('h2', tomato.productName).should('be.visible')
        })
      })
    })
  })
})
describe('Buyer interactions', () => {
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

  it('E2E-14: creates an item request and verifies persistence', () => {
    const username = `e2e_buyer_${Date.now()}`
    const password = 'E2eTest123!'
    const itemName = 'Mango'
    const description = 'Fresh mango requested for E2E testing'

    // Register a new buyer.
    cy.visit('/register')
    cy.get('input[name="role"][value="buyer"]').check({ force: true })
    cy.get('input[autocomplete="username"]').type(username)
    cy.get('input[autocomplete="email"]').type(`${username}@example.com`)
    cy.get('input[autocomplete="new-password"]').eq(0).type(password)
    cy.get('input[autocomplete="new-password"]').eq(1).type(password)
    cy.get('input[autocomplete="street-address"]').type('100 Test Street')
    cy.get('input[autocomplete="address-level2"]').type('Calgary')
    cy.get('input[autocomplete="postal-code"]').type('T2P 1J9')

    cy.contains('button', 'Create account').click()
    cy.location('pathname', { timeout: 20000 }).should('eq', '/')

    // Open the item request form.
    cy.visit('/buyer/request/new')
    cy.contains('h1', 'Create Item Request').should('be.visible')

    // Complete the request form.
    cy.get('input[placeholder="e.g. Potatoes"]').type(itemName)
    cy.get('textarea').type(description)
    cy.get('input[type="number"]').eq(0).clear().type('3')
    cy.get('select').select('kg')
    cy.get('input[type="number"]').eq(1).clear().type('5.00')

    // Monitor the real backend request.
    cy.intercept('POST', '**/api/item-requests').as('createRequest')

    // Submit the item request.
    cy.contains('button', 'Create Request').click()

    cy.wait('@createRequest')
      .its('response.statusCode')
      .should('be.oneOf', [200, 201])

    // Verify redirection to the buyer dashboard.
    cy.location('pathname').should('eq', '/buyer')
    cy.contains('h2', 'My Item Requests').should('be.visible')

    // Verify the submitted request details.
    cy.contains('.request-table tbody tr', itemName)
      .within(() => {
        cy.contains(description).should('be.visible')
        cy.contains('3').should('be.visible')
        cy.contains('kg').should('be.visible')
        cy.contains('5.00').should('be.visible')
        cy.get('.status-badge').should('contain.text', 'open')
      })

    // Refresh and verify the saved request is retrieved.
    cy.intercept('GET', '**/api/item-requests/mine').as('loadRequests')

    cy.reload()

    cy.wait('@loadRequests')
      .its('response.statusCode')
      .should('eq', 200)

    cy.contains('.request-table tbody tr', itemName)
      .should('be.visible')
      .and('contain.text', description)
  })
})

describe('Account access', () => {
  beforeEach(() => {
  // Prevent API requests outside the isolated E2E backend.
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

  it('E2E-USER-001: registers, logs in and updates buyer profile', () => {
    const username = `e2e_buyer_${Date.now()}`
    const password = 'E2eTest123!'
    const email = `${username}@example.com`
    const updatedEmail = `updated_${email}`

    // 1. Open the application
    cy.visit('/')
    cy.contains('h1', 'Marketplace').should('be.visible')

    // 2. Register a new buyer
    cy.visit('/register')

    cy.get('input[name="role"][value="buyer"]')
      .check({ force: true })

    cy.get('input[autocomplete="username"]').type(username)
    cy.get('input[autocomplete="email"]').type(email)

    cy.get('input[autocomplete="new-password"]')
      .eq(0).type(password)

    cy.get('input[autocomplete="new-password"]')
      .eq(1).type(password)

    cy.get('input[autocomplete="street-address"]')
      .type('100 Test Street')

    cy.get('input[autocomplete="address-level2"]')
      .type('Calgary')

    cy.get('input[autocomplete="postal-code"]')
      .type('T2P 1J9')

    // Monitor the actual registration API request.
    cy.intercept(
    'POST',
    'http://127.0.0.1:8001/api/auth/register'
    ).as('registerBuyer')

    cy.contains('button', 'Create account').click()

    // Verify successful account creation.
    cy.wait('@registerBuyer')
    .its('response.statusCode')
    .should('eq', 201)

    // Registration automatically logs in the buyer.
    cy.location('pathname', { timeout: 20000 })
    .should('eq', '/')

    cy.contains('h1', 'Marketplace').should('be.visible')

    // 3. Log in with the registered account
    cy.clearLocalStorage()
    cy.clearAllSessionStorage()
    cy.clearCookies()

    cy.visit('/login')

    cy.get('input[autocomplete="username"]')
      .clear().type(username)

    cy.get('input[autocomplete="current-password"]')
      .type(password)

    cy.contains('button', 'Log in').click()

    cy.location('pathname', { timeout: 20000 })
      .should('not.eq', '/login')

    // 4. Open and verify the buyer profile
    cy.visit('/settings')

    cy.contains('h1', 'Settings').should('be.visible')
    cy.contains(username).should('be.visible')
    cy.contains('Buyer').should('be.visible')

    // 5. Update the email address
    cy.get('.profile-form input[autocomplete="email"]')
      .clear().type(updatedEmail)

    cy.contains('button', 'Save Email').click()
    cy.contains('Email updated.').should('be.visible')

    // 6. Clear the session and log in again
    cy.clearLocalStorage()
    cy.clearAllSessionStorage()
    cy.clearCookies()

    cy.visit('/login')

    cy.get('input[autocomplete="username"]')
      .clear().type(username)

    cy.get('input[autocomplete="current-password"]')
      .type(password)

    cy.contains('button', 'Log in').click()

    cy.location('pathname', { timeout: 20000 })
      .should('not.eq', '/login')

    // 7. Verify that the updated email persists
    cy.visit('/settings')

    cy.get('.profile-form input[autocomplete="email"]')
      .should('have.value', updatedEmail)
  })
})

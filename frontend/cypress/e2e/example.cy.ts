import { createSeller, loginAs } from '../support/commands'

describe('Farmers market', () => {
  beforeEach(() => {
    cy.viewport(1440, 900)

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

  it('visits the app root url', () => {
    cy.visit('/')
    cy.contains('h1', 'Marketplace').should('be.visible')
  })

  // E2E-16: Access analytics reports as an authenticated seller.
  it('logs in and navigates to the reports page', () => {
    // Create and authenticate a real seller.
    createSeller().then((seller) => {
      loginAs(seller.username)
    })

    // Monitor actual report API requests.
    cy.intercept('GET', '**/api/reports/marketplace-activity')
      .as('marketplaceActivity')

    cy.intercept('GET', '**/api/reports/food-recovery')
      .as('foodRecovery')

    cy.intercept('GET', '**/api/reports/inventory-utilization')
      .as('inventoryUtilization')

    cy.intercept('GET', '**/api/reports/regional-impact')
      .as('regionalImpact')

    // Navigate to Reports.
    cy.contains('nav a', 'Reports', {
      timeout: 20000
    }).click()

    cy.location('pathname').should('eq', '/reports')

    // Verify successful report API responses.
    cy.wait('@marketplaceActivity')
      .its('response.statusCode').should('eq', 200)

    cy.wait('@foodRecovery')
      .its('response.statusCode').should('eq', 200)

    cy.wait('@inventoryUtilization')
      .its('response.statusCode').should('eq', 200)

    cy.wait('@regionalImpact')
      .its('response.statusCode').should('eq', 200)

    // Verify the Reports page and report sections.
    cy.contains('h1', 'App SD12 Metrics').should('be.visible')
    cy.contains('h2', 'Food Recovery').should('be.visible')
    cy.contains('h2', 'Inventory Utilization').should('be.visible')
    cy.contains('h2', 'Regional Impact').should('be.visible')
  })
})

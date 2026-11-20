// https://on.cypress.io/api

describe('Farmers market', () => {
  it('visits the app root url', () => {
    cy.visit('/')
    cy.contains('h1', 'Marketplace').should('be.visible')
  })

  it('logs in and navigates to the reports page', () => {
    // Mock successful seller login
    cy.intercept('POST', '**/api/auth/login', {
      statusCode: 200,
      body: {
        access_token: 'test-token',
        user: {
          id: 3,
          username: 'test_seller',
          email: null,
          role: 'seller',
        },
      },
    }).as('login')

    // Mock report API responses
    cy.intercept('GET', '**/api/reports/marketplace-activity', {
      statusCode: 200,
      body: {
        total_listings: 5,
        active_listings: 4,
        total_orders: 3,
        completed_orders: 2,
        cancelled_orders: 1,
        completed_order_value: 50,
        quantity_sold: 10,
      },
    })

    cy.intercept('GET', '**/api/reports/food-recovery', {
      statusCode: 200,
      body: [],
    })

    cy.intercept('GET', '**/api/reports/inventory-utilization', {
      statusCode: 200,
      body: [],
    })

    cy.intercept('GET', '**/api/reports/regional-impact', {
      statusCode: 200,
      body: [],
    })

    cy.intercept('GET', '**/api/orders', {
      statusCode: 200,
      body: [],
    })

    // Visit login page
    cy.visit('/login')

    // Enter login details
    cy.get('input[autocomplete="username"]').type('test_seller')
    cy.get('input[autocomplete="current-password"]').type('test-password')
    cy.contains('button', 'Log in').click()

    cy.wait('@login')

    // Navigate to Reports
    cy.contains('nav a', 'Reports').click()

    // Verify Reports page
    cy.contains('h1', 'App SD12 Metrics').should('be.visible')
    cy.contains('Food Recovery').should('be.visible')
    cy.contains('Regional Impact').should('be.visible')
  })
})

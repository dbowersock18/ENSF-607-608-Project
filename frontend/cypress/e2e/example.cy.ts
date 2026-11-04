// https://on.cypress.io/api

describe('Farmers market', () => {
  it('visits the app root url', () => {
    cy.visit('/')
    cy.contains('h1', 'Marketplace')
  })

  it('navigates to the reports page', () => {
    cy.visit('/')
    cy.contains('nav a', 'Reports').click()
    cy.contains('h1', 'Reports')
  })
})

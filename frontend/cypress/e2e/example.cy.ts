// https://on.cypress.io/api

describe('Dashboard', () => {
  it('visits the app root url', () => {
    cy.visit('/')
    cy.contains('h1', 'Waste dashboard')
  })

  it('navigates to the goals page', () => {
    cy.visit('/')
    cy.contains('nav a', 'Goals').click()
    cy.contains('h1', 'Sustainability goals')
  })
})

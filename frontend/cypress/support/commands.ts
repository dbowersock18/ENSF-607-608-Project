/// <reference types="cypress" />
// ***********************************************
// This example commands.ts shows you how to
// create various custom commands and overwrite
// existing commands.
//
// For more comprehensive examples of custom
// commands please read more here:
// https://on.cypress.io/custom-commands
// ***********************************************
//
//
// -- This is a parent command --
// Cypress.Commands.add('login', (email, password) => { ... })
//
//
// -- This is a child command --
// Cypress.Commands.add('drag', { prevSubject: 'element'}, (subject, options) => { ... })
//
//
// -- This is a dual command --
// Cypress.Commands.add('dismiss', { prevSubject: 'optional'}, (subject, options) => { ... })
//
//
// -- This will overwrite an existing command --
// Cypress.Commands.overwrite('visit', (originalFn, url, options) => { ... })
//
// declare global {
//   namespace Cypress {
//     interface Chainable {
//       login(email: string, password: string): Chainable<void>
//       drag(subject: string, options?: Partial<TypeOptions>): Chainable<Element>
//       dismiss(subject: string, options?: Partial<TypeOptions>): Chainable<Element>
//       visit(originalFn: CommandOriginalFn, url: string, options: Partial<VisitOptions>): Chainable<Element>
//     }
//   }
// }

const API_URL = 'http://127.0.0.1:8001/api'

// Password used only for automatically generated test accounts.
const TEST_PASSWORD = 'E2eTest123!'

function uniqueId() {
  return `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`
}

// Shared test address.
const address = {
  street: '100 Test Street',
  city: 'Calgary',
  province: 'AB',
  country: 'Canada'
}

// Authenticate a test account through the real API.
export function loginAccount(username: string) {
  return cy.request({
    method: 'POST',
    url: `${API_URL}/auth/login`,
    body: {
      username,
      password: TEST_PASSWORD
    },
    log: false
  }).then(({ status, body }) => {
    expect(status).to.eq(200)
    expect(body.access_token).to.be.a('string')

    return {
      username,
      password: TEST_PASSWORD,
      token: body.access_token as string,
      user: body.user
    }
  })
}

// Create a unique buyer with an address.
export function createBuyer() {
  const username = `e2e_buyer_${uniqueId()}`

  return cy.request({
    method: 'POST',
    url: `${API_URL}/auth/register`,
    body: {
      username,
      password: TEST_PASSWORD,
      email: `${username}@example.com`,
      role: 'buyer'
    },
    log: false
  }).then(({ status }) => {
    expect(status).to.eq(201)

    return loginAccount(username)
  }).then((buyer) => {
    return cy.request({
      method: 'PUT',
      url: `${API_URL}/buyers/me`,
      headers: {
        Authorization: `Bearer ${buyer.token}`
      },
      body: {
        address: {
          ...address,
          postal_code: 'T2P 1J9'
        }
      },
      log: false
    }).then(({ status }) => {
      expect(status).to.eq(200)

      return buyer
    })
  })
}

// Create a unique seller and their store.
export function createSeller() {
  const username = `e2e_seller_${uniqueId()}`
  const storeName = `Test Farm ${uniqueId()}`

  return cy.request({
    method: 'POST',
    url: `${API_URL}/auth/register/seller`,
    body: {
      username,
      password: TEST_PASSWORD,
      email: `${username}@example.com`,
      role: 'seller',
      store: {
        name: storeName,
        description: 'Farm created for E2E testing',
        address: {
          ...address,
          postalCode: 'T2P 1J9'
        }
      }
    },
    log: false
  }).then(({ status, body }) => {
    expect(status).to.eq(201)

    const storeId = body.store.id as number

    return loginAccount(username).then((seller) => {
      return {
        ...seller,
        storeId,
        storeName
      }
    })
  })
}

// Log in through the browser interface.
export function loginAs(username: string) {
  cy.clearAllLocalStorage()
  cy.clearAllSessionStorage()
  cy.clearAllCookies()

  cy.visit('/login')

  cy.get('input[autocomplete="username"]')
    .type(username)

  cy.get('input[autocomplete="current-password"]')
    .type(TEST_PASSWORD, { log: false })

  cy.contains('button', 'Log in').click()

  cy.location('pathname', { timeout: 20000 })
    .should('not.eq', '/login')
}

// Create a listing with a unique product.
export function createListing(
  token: string,
  storeId: number,
  name: string,
  price: number,
  quantity: number
) {
  const productName = `${name} ${uniqueId()}`

  return cy.request({
    method: 'POST',
    url: `${API_URL}/listings`,
    headers: {
      Authorization: `Bearer ${token}`
    },
    body: {
      storeId,
      title: `Listing ${productName}`,
      products: [
        {
          name: productName,
          description: `Fresh ${name} for E2E testing`,
          category: 'Vegetables',
          price: price.toFixed(2),
          unit: 'kg',
          quantity
        }
      ]
    },
    log: false
  }).then(({ status, body }) => {
    expect(status).to.eq(201)

    return {
      listingId: body.id as number,
      productId: body.products[0].id as number,
      productName,
      storeId,
      price,
      quantity
    }
  })
}
// Wait for the RabbitMQ worker to reserve an order.
export function waitForReservedOrder(
  token: string,
  orderId: number,
  attempts = 40
): Cypress.Chainable<number> {
  return cy.request({
    method: 'GET',
    url: `${API_URL}/orders/${orderId}`,
    headers: {
      Authorization: `Bearer ${token}`
    },
    log: false
  }).then(({ status, body }) => {
    expect(status).to.eq(200)

    if (body.status === 'reserved') {
      return cy.wrap(orderId)
    }

    if (body.status === 'cancelled') {
      throw new Error(`Order ${orderId} was cancelled`)
    }

    if (attempts <= 1) {
      throw new Error(`Order ${orderId} was not reserved`)
    }

    return cy.wait(500).then(() => {
      return waitForReservedOrder(
        token,
        orderId,
        attempts - 1
      )
    })
  })
}
// Create an order and wait until its inventory is reserved.
export function createReservedOrder(
  buyerToken: string,
  storeId: number,
  productId: number,
  quantity = 1
) {
  return cy.request({
    method: 'POST',
    url: `${API_URL}/orders`,
    headers: {
      Authorization: `Bearer ${buyerToken}`
    },
    body: {
      storeId,
      items: [
        {
          productId,
          quantity
        }
      ]
    },
    log: false
  }).then(({ status, body }) => {
    expect(status).to.eq(202)
    expect(body.orderId).to.be.a('number')

    return waitForReservedOrder(
      buyerToken,
      body.orderId
    )
  })
}
// Complete a reserved order as its seller.
export function completeOrder(
  sellerToken: string,
  orderId: number
) {
  return cy.request({
    method: 'POST',
    url: `${API_URL}/orders/${orderId}/complete`,
    headers: {
      Authorization: `Bearer ${sellerToken}`
    },
    log: false
  }).then(({ status, body }) => {
    expect(status).to.eq(200)
    expect(body.status).to.eq('completed')

    return orderId
  })
}

